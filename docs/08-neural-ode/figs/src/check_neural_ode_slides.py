"""Independent mathematical checks for neural-ode-slides.tex.

Run after activating the course environment. This script executes no notebook.
The report records the tested cases, errors, and limits of the checks.
"""
from pathlib import Path

import numpy as np
from scipy.integrate import quad, solve_ivp
import sympy as sp


REPORT = []


def record(name, value):
    REPORT.append(f"{name} = {value}")


def finite_difference(fun, parameters, eps=1e-5):
    basis = np.eye(len(parameters))
    return np.array([(fun(parameters+eps*v)-fun(parameters-eps*v))/(2*eps) for v in basis])


# Compare one-step errors and errors on a fixed interval for y'=y.
def step(y, h, order):
    if order == 1:
        return y+h*y
    if order == 2:
        return y+h*(y+.5*h*y)
    k1 = y
    k2 = y+.5*h*k1
    k3 = y+.5*h*k2
    k4 = y+h*k3
    return y+h*(k1+2*k2+2*k3+k4)/6


for order in [1, 2, 4]:
    global_errors, local_errors = [], []
    for n in [10, 20, 40]:
        h = 1/n
        y = 1.
        for _ in range(n):
            y = step(y, h, order)
        global_errors.append(abs(y-np.e))
        local_errors.append(abs(step(1., h, order)-np.exp(h)))
    global_rates = np.log2(np.array(global_errors[:-1])/global_errors[1:])
    local_rates = np.log2(np.array(local_errors[:-1])/local_errors[1:])
    assert np.all(np.abs(global_rates-order) < .15)
    assert np.all(np.abs(local_rates-(order+1)) < .15)
    record(f"order {order} global convergence rates", global_rates)
    record(f"order {order} local convergence rates", local_rates)

b = sp.symbols('b', real=True)
value = b**2/2
assert sp.diff(value, b) == b
record("constraint x+y=b, optimal value and multiplier", "V=b^2/2, lambda=V'=b")

# A nonsymmetric residual tests the transpose and explicit parameter term.
def residual_case(p):
    A = np.array([[2.+p[0], 1.], [-.5, 3.]])
    rhs = np.array([1., p[1]])
    u = np.linalg.solve(A, rhs)
    error = u-np.array([.2, -.1])
    loss = .5*error@error+.15*(p@p)
    lam = np.linalg.solve(A.T, error)
    residual_parameters = np.column_stack([[u[0], 0.], [0., -1.]])
    gradient = .3*p-residual_parameters.T@lam
    return loss, gradient


p = np.array([.4, .7])
g_fd = finite_difference(lambda q: residual_case(q)[0], p)
np.testing.assert_allclose(residual_case(p)[1], g_fd, rtol=1e-8, atol=1e-10)
record("nonsymmetric residual gradient", residual_case(p)[1])
record("nonsymmetric residual finite difference", g_fd)

# The source-adjoint polynomial and its factor agree with the normalized loss.
x = sp.symbols('x', real=True)
a0, a1 = sp.symbols('a0 a1', real=True)
state = a0*x*(1-x)/2+a1*(x-x**3)/6
target = 2*x*(1-x)
loss = sp.integrate((state-target)**2/2, (x, 0, 1))
primitive = sp.integrate(sp.integrate(-(state-target), x), x)
lam = sp.expand(primitive-primitive.subs(x, 0)
                +(primitive.subs(x, 0)-primitive.subs(x, 1))*x)
assert sp.simplify(-sp.diff(lam, x, 2)-(state-target)) == 0
assert lam.subs(x, 0) == 0 and lam.subs(x, 1) == 0
for a, ds in [(a0, 1), (a1, x)]:
    assert sp.simplify(sp.diff(loss, a)-sp.integrate(lam*ds, (x, 0, 1))) == 0
assert sp.expand(lam.subs({a0: 2, a1: 0})) == x**3/6-x**4/12-x/12
assert loss.subs({a0: 2, a1: 0}) == sp.Rational(1, 60)
record("rod symbolic source derivative checks", "constant and linear source perturbations passed")
record("rod normalized loss at s=2", loss.subs({a0: 2, a1: 0}))

# A nonautonomous two-state ODE tests transposes, integration signs, and endpoints.
T0, T1 = .2, 1.4
Z0 = np.array([.7, -.4])
TARGET = np.array([.1, -.2])
THETA = np.array([.2, -.3, .4])
SOLVER = dict(method='DOP853', rtol=2e-12, atol=2e-13, dense_output=True)


def field(t, z, theta):
    A = np.array([[theta[0], 1.1], [-.6, theta[1]]])
    return A@z+np.array([theta[2]*t, .2*np.sin(t)])


def jacobians(t, z, theta):
    A = np.array([[theta[0], 1.1], [-.6, theta[1]]])
    B = np.array([[z[0], 0., t], [0., z[1], 0.]])
    return A, B


def forward(theta, z0=Z0, t0=T0, t1=T1):
    sol = solve_ivp(lambda t, z: field(t, z, theta), (t0, t1), z0, **SOLVER)
    assert sol.success
    return sol


def terminal_loss(theta, z0=Z0, t0=T0, t1=T1):
    error = forward(theta, z0, t0, t1).y[:, -1]-TARGET
    return .5*error@error


def adjoint(theta, z0=Z0):
    sol = forward(theta, z0)
    terminal = sol.y[:, -1]-TARGET

    def backward(t, augmented):
        A, B = jacobians(t, sol.sol(t), theta)
        l = augmented[:2]
        return np.r_[-A.T@l, -B.T@l]

    back = solve_ivp(backward, (T1, T0), np.r_[terminal, np.zeros(3)], **SOLVER)
    assert back.success
    return back.y[2:, -1], back.y[:2, -1], terminal, sol


g_theta, g_z0, l1, sol = adjoint(THETA)
g_theta_fd = finite_difference(terminal_loss, THETA)
g_z0_fd = finite_difference(lambda z: terminal_loss(THETA, z), Z0)
np.testing.assert_allclose(g_theta, g_theta_fd, rtol=1e-8, atol=1e-10)
np.testing.assert_allclose(g_z0, g_z0_fd, rtol=1e-8, atol=1e-10)
g_time = np.array([-g_z0@field(T0, Z0, THETA), l1@field(T1, sol.y[:, -1], THETA)])
g_time_fd = finite_difference(lambda times: terminal_loss(THETA, t0=times[0], t1=times[1]),
                              np.array([T0, T1]))
np.testing.assert_allclose(g_time, g_time_fd, rtol=1e-8, atol=1e-10)
record("ODE parameter gradient", g_theta)
record("ODE parameter finite difference", g_theta_fd)
record("ODE initial-state gradient", g_z0)
record("ODE initial-state finite difference", g_z0_fd)
record("ODE initial- and final-time gradients", g_time)
record("ODE endpoint-time finite differences", g_time_fd)

# A parameter-dependent initial condition requires the extra boundary term.
z0_param = Z0+np.array([THETA[0]**2, 0.])
g_param, l0, _, _ = adjoint(THETA, z0_param)
g_param[0] += 2*THETA[0]*l0[0]
g_param_fd = finite_difference(lambda q: terminal_loss(q, Z0+np.array([q[0]**2, 0.])), THETA)
np.testing.assert_allclose(g_param, g_param_fd, rtol=1e-8, atol=1e-10)
record("parameter-dependent initial-state gradient", g_param)

# Multiple state observations require adjoint jumps at all observation times.
times = np.array([.6, 1., T1])
targets = np.array([[.2, -.2], [.3, -.1], TARGET])


def observation_loss(theta):
    values = forward(theta).sol(times).T
    return .5*np.sum((values-targets)**2)


augmented = np.zeros(5)
for i in range(len(times)-1, -1, -1):
    augmented[:2] += sol.sol(times[i])-targets[i]
    previous = times[i-1] if i else T0

    def backward(t, a):
        A, B = jacobians(t, sol.sol(t), THETA)
        return np.r_[-A.T@a[:2], -B.T@a[:2]]

    back = solve_ivp(backward, (times[i], previous), augmented, **SOLVER)
    assert back.success
    augmented = back.y[:, -1]
g_observation_fd = finite_difference(observation_loss, THETA)
np.testing.assert_allclose(augmented[2:], g_observation_fd, rtol=1e-8, atol=1e-10)
record("multiple-observation adjoint gradient", augmented[2:])
record("multiple-observation finite difference", g_observation_fd)

# Finite-step reverse mode differentiates Euler's update, rather than the exact flow.
rate, initial, desired = .4, 1.2, .5
exact_state = initial*np.exp(rate)
exact_gradient = (exact_state-desired)*exact_state
for n in [8, 32, 128]:
    h = 1/n
    states = initial*(1+h*rate)**np.arange(n+1)
    lam = states[-1]-desired
    grad = 0.
    for j in range(n-1, -1, -1):
        grad += h*lam*states[j]
        lam *= 1+h*rate
    loss_euler = lambda p: .5*(initial*(1+h*p[0])**n-desired)**2
    np.testing.assert_allclose(grad, finite_difference(loss_euler, np.array([rate]))[0], rtol=1e-8)
    assert not np.isclose(grad, exact_gradient)
    record(f"Euler {n}-step gradient and continuous gradient", [grad, exact_gradient])

# Gaussian latent-variable model: the exact posterior makes ELBO equal log evidence.
observed, variance = .7, .3
posterior_mean = observed/(1+variance)
posterior_var = variance/(1+variance)
expected_log_likelihood = -.5*np.log(2*np.pi*variance)-((observed-posterior_mean)**2+posterior_var)/(2*variance)
kl = .5*(posterior_mean**2+posterior_var-1-np.log(posterior_var))
log_evidence = -.5*np.log(2*np.pi*(1+variance))-.5*observed**2/(1+variance)
np.testing.assert_allclose(expected_log_likelihood-kl, log_evidence, atol=1e-14)
record("Gaussian ELBO and exact log evidence", [expected_log_likelihood-kl, log_evidence])
intensity, duration, events = 2., 1.5, 3
log_poisson = events*np.log(intensity)-quad(lambda t: intensity, 0, duration)[0]
np.testing.assert_allclose(log_poisson, events*np.log(intensity)-intensity*duration)
record("constant-intensity ordered-event log likelihood", log_poisson)

# Nonorthogonal vector-field dictionary: inner products alone are not coefficients.
F = np.array([[1., 1.], [0., 1.], [1., 2.], [-1., .5]])
coefficients = np.array([2., -1.])
velocities = F@coefficients
G, projections = F.T@F/len(F), F.T@velocities/len(F)
np.testing.assert_allclose(np.linalg.solve(G, projections), coefficients)
assert not np.allclose(projections, coefficients)
record("nonorthogonal Gram matrix", G)
record("inner products and least-squares coefficients", [projections.tolist(), coefficients.tolist()])
assert not np.isclose(.5*np.exp(1)+.5*np.exp(-1), 1.)
record("averaged separate trajectories versus combined-field trajectory", [np.cosh(1), 1.])

# Exact Hamiltonian flow and numerical integration have different invariants.
J = np.array([[0., 1.], [-1., 0.]])
y = np.array([1., .4])
np.testing.assert_allclose(y@J@y, 0., atol=1e-15)
h = .1
M = np.eye(2)+h*J
assert not np.allclose(M.T@J@M, J)
assert not np.isclose(np.linalg.norm(M@y)**2, np.linalg.norm(y)**2)
record("forward-Euler harmonic-oscillator energy ratio", np.linalg.norm(M@y)**2/np.linalg.norm(y)**2)
record("scope", "These checks test analytic examples and numerical identities. They do not certify all ODEs, learned models, solvers, or datasets.")

report = Path(__file__).with_name('check_neural_ode_slides-report.txt')
report.write_text('\n'.join(REPORT)+'\n')
print('\n'.join(REPORT))
