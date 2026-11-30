# Constrained Optimization and Adjoint Methods

A heater supplies one room, and a thermometer measures the temperature in a neighboring room.
The wall conductances are unknown.
Which conductances should change to bring the predicted temperature closer to the measurement?

The forward model predicts temperatures from conductances.
An inverse update needs the derivative of the measurement loss with respect to each conductance.
The adjoint computes these derivatives through one additional linear solve for a scalar objective.

The worked examples below identify wall conductances and heat sources.
The state is the temperature, the parameters describe the unknown physics, and the objective measures disagreement with observations.
All vector gradients are column vectors, and every derivation uses the sign convention $\mathcal L=J-\lambda^T R$ for a residual $R=0$.

A [notebook version](adjoint-methods-worked-examples.ipynb) includes the verification code and embeds all diagrams.

## 1. Heat exchange between two rooms

### Temperatures and conductances

Room A receives a known heater power $Q=30$ W.
Room B has a thermometer that reads $25^\circ\mathrm C$.
Both rooms exchange heat with the outdoors at $T_{\rm out}=10^\circ\mathrm C$.

The unknown conductances are $k_1$ from Room A to outdoors, $k_2$ through the shared wall, and $k_3$ from Room B to outdoors.
Each conductance has units W/K.
A larger conductance produces a larger heat flow for a given temperature difference.

Use temperature above ambient as the state,

$$
u_A=T_A-T_{\rm out},\qquad u_B=T_B-T_{\rm out}.
$$

The observed state in Room B is therefore $u_B^{\rm obs}=15$ K.
Temperature differences have the same numerical value in kelvin and degrees Celsius.
The outdoor reference state is zero.

Assume steady linear conduction and no other heat sources.
The heat balances are

$$
\begin{aligned}
k_1u_A+k_2(u_A-u_B)&=30,\\
k_3u_B+k_2(u_B-u_A)&=0.
\end{aligned}
$$

The first balance accounts for the heater and both heat-loss paths from Room A.
The second balance equates the heat received from Room A with the heat lost outdoors.
Collecting terms gives the forward system

$$
\underbrace{\begin{bmatrix}
k_1+k_2&-k_2\\
-k_2&k_2+k_3
\end{bmatrix}}_{K(k)}
\underbrace{\begin{bmatrix}u_A\\u_B\end{bmatrix}}_u
=\underbrace{\begin{bmatrix}30\\0\end{bmatrix}}_q.
$$

For positive conductances, $K$ is symmetric positive definite.
Its solution gives the temperatures for a chosen parameter vector $k$.
The inverse problem adjusts $k$ to reduce the error at Room B.

### A forward prediction and its error

Start with $k_1=k_2=k_3=1$ W/K.
The forward system becomes

$$
\begin{bmatrix}2&-1\\-1&2\end{bmatrix}
\begin{bmatrix}u_A\\u_B\end{bmatrix}
=\begin{bmatrix}30\\0\end{bmatrix}.
$$

The second row gives $u_A=2u_B$.
Substituting into the first gives $3u_B=30$, so

$$
u=\begin{bmatrix}20\\10\end{bmatrix},\qquad
T_A=30^\circ\mathrm C,\quad T_B=20^\circ\mathrm C.
$$

Room B is five degrees colder than the measurement.
Use the squared measurement error as the objective,

$$
J(u)=\frac12(u_B-15)^2=12.5.
$$

The derivative of this objective with respect to the state is

$$
e=\nabla_uJ=\begin{bmatrix}0\\u_B-15\end{bmatrix}
=\begin{bmatrix}0\\-5\end{bmatrix}.
$$

The zero component means the loss has no explicit dependence on $u_A$.
Room A still affects the measured temperature through the heat balances.
The left panel below shows the current state, and the other panels show the adjoint and parameter derivatives derived next.

![The same room network shown with forward states, adjoint states, and signed conductance derivatives.](figs/adjoint-room-network.svg)

*The forward states are temperatures above the outdoor reference.
The adjoint is driven by the signed error at Room B.
The shared-wall derivative uses differences across that wall in both fields.*

## 2. Differentiate the forward system

The ordinary chain rule expresses the derivative of the loss through the state sensitivity,

$$
\frac{dJ}{dk_i}=e^T\frac{\partial u}{\partial k_i}.
$$

The heater power is fixed, so differentiating $K(k)u(k)=q$ gives

$$
K_i u+K\frac{\partial u}{\partial k_i}=0,
\qquad K_i=\frac{\partial K}{\partial k_i}.
$$

The state sensitivity therefore satisfies a linear system with the same matrix as the forward solve,

$$
K\frac{\partial u}{\partial k_i}=-K_i u.
$$

Each parameter changes the right-hand side of this sensitivity equation.
The matrix derivatives for the room model are

$$
K_1=\begin{bmatrix}1&0\\0&0\end{bmatrix},\quad
K_2=\begin{bmatrix}1&-1\\-1&1\end{bmatrix},\quad
K_3=\begin{bmatrix}0&0\\0&1\end{bmatrix}.
$$

Using $u=(20,10)^T$ gives

$$
K\frac{\partial u}{\partial k_1}=\begin{bmatrix}-20\\0\end{bmatrix},\quad
K\frac{\partial u}{\partial k_2}=\begin{bmatrix}-10\\10\end{bmatrix},\quad
K\frac{\partial u}{\partial k_3}=\begin{bmatrix}0\\-10\end{bmatrix}.
$$

Solving these systems produces

$$
\frac{\partial u}{\partial k_1}=\frac13\begin{bmatrix}-40\\-20\end{bmatrix},\quad
\frac{\partial u}{\partial k_2}=\frac13\begin{bmatrix}-10\\10\end{bmatrix},\quad
\frac{\partial u}{\partial k_3}=\frac13\begin{bmatrix}-10\\-20\end{bmatrix}.
$$

The chain rule multiplies the second component of each sensitivity by the error $-5$.
The resulting parameter derivatives are

| Parameter | $\partial u_B/\partial k_i$ | $dJ/dk_i$ | Descent direction |
|---|---:|---:|---|
| $k_1$ | $-20/3$ | $100/3$ | Decrease |
| $k_2$ | $10/3$ | $-50/3$ | Increase |
| $k_3$ | $-20/3$ | $100/3$ | Decrease |

The exterior conductances should decrease to retain more heat.
The shared-wall conductance should increase to supply more heat to Room B.
These directions follow from the local derivatives at the current parameter values.

For $P$ conductance parameters, this direct method generally needs $P$ additional right-hand-side solves.
A factorization of $K$ can be reused, but each sensitivity still requires a solve.
Can the scalar loss derivative be computed without forming every state-sensitivity vector?

## 3. Rearrange the chain rule

The sensitivity equation can be written as $u_{,i}=-K^{-1}K_i u$.
The inverse denotes a linear solve and need not be formed.
Substituting into the chain rule gives

$$
\frac{dJ}{dk_i}=-e^TK^{-1}K_i u.
$$

The row vector $e^TK^{-1}$ is the same for every parameter.
Compute that vector once by defining $\lambda^T=e^TK^{-1}$.
Transposing this identity gives the **adjoint equation**,

$$
\boxed{K^T\lambda=e.}
$$

The adjoint depends on the current forward state through the error $e$.
Once it is available, every parameter derivative follows from a contraction,

$$
\boxed{\frac{dJ}{dk_i}=-\lambda^TK_i u.}
$$

![Direct differentiation solves for every state sensitivity, while the adjoint solves once and then evaluates parameter contractions.](figs/adjoint-solve-comparison.svg)

*Both methods differentiate the same forward problem.
The adjoint reduces the number of linear solves for a scalar objective.
Evaluating and assembling all parameter derivatives still requires computation.*

### Solve the room adjoint

For the current room model, the adjoint equation is

$$
\begin{bmatrix}2&-1\\-1&2\end{bmatrix}
\begin{bmatrix}\lambda_A\\\lambda_B\end{bmatrix}
=\begin{bmatrix}0\\-5\end{bmatrix}.
$$

Its solution is

$$
\lambda=\begin{bmatrix}-5/3\\-10/3\end{bmatrix}.
$$

The error at the thermometer supplies a signed right-hand side.
Solving the transposed system determines how perturbations of the heat balances affect the loss.
The adjoint has units determined by this sensitivity relation and need not have temperature units.

The forward and adjoint matrices agree here because the conduction matrix is symmetric.
A nonsymmetric model requires the transpose.
Symmetry does not remove the adjoint solve because its right-hand side differs from the heater input.

### A wall derivative combines differences across that wall

For the shared wall, substituting $K_2$ gives

$$
\begin{aligned}
\frac{dJ}{dk_2}
&=-\begin{bmatrix}\lambda_A&\lambda_B\end{bmatrix}
\begin{bmatrix}1&-1\\-1&1\end{bmatrix}
\begin{bmatrix}u_A\\u_B\end{bmatrix}\\
&=-(\lambda_A-\lambda_B)(u_A-u_B).
\end{aligned}
$$

The forward difference is $u_A-u_B=10$.
The adjoint difference is $\lambda_A-\lambda_B=5/3$.
Their negative product gives $dJ/dk_2=-50/3$.

The exterior walls have zero reference state and zero adjoint value outside.
Their derivatives are

$$
\frac{dJ}{dk_1}=-\lambda_Au_A=\frac{100}{3},\qquad
\frac{dJ}{dk_3}=-\lambda_Bu_B=\frac{100}{3}.
$$

All derivatives agree with direct differentiation.
A wall with zero forward temperature difference has zero conductance sensitivity in this model.
A wall with zero adjoint difference also has zero first-order influence on this objective.

### Take an inverse update

A gradient step uses $k^{\rm new}=k-\eta\nabla_kJ$.
With $\eta=0.005$, the updated conductances are

$$
k^{\rm new}=\begin{bmatrix}5/6\\13/12\\5/6\end{bmatrix}.
$$

Solving the forward system again gives

$$
u^{\rm new}=\begin{bmatrix}23\\13\end{bmatrix},\qquad
T_B^{\rm new}=23^\circ\mathrm C,\qquad J^{\rm new}=2.
$$

The measurement loss decreases from $12.5$ to $2$.
A finite step requires a new forward solve to assess its effect, and other step sizes can increase the loss.
An optimizer must also preserve positive conductances, for example through bounds or a positive parameterization.

A single measured temperature cannot uniquely determine these three conductances.
Different parameter combinations can reproduce the same observation.
Additional heater experiments, sensors, or prior constraints are needed to distinguish them.

## 4. Why a Lagrange multiplier gives the adjoint

The room model defines a feasible state through the residual

$$
R(u,k)=K(k)u-q=0.
$$

Introduce a multiplier $\lambda$ and define the Lagrangian

$$
\mathcal L(u,k,\lambda)=J(u)-\lambda^TR(u,k).
$$

At every feasible state, $\mathcal L=J$ for any multiplier.
Differentiating along the feasible solution $u(k)$ gives

$$
\frac{dJ}{dk_i}
=\left(e^T-\lambda^TK\right)\frac{\partial u}{\partial k_i}
-\lambda^TK_i u.
$$

If $\lambda$ depends on $k$, its derivative contributes a term proportional to $R$, which vanishes at a feasible state.
Choosing $K^T\lambda=e$ cancels the entire state-sensitivity term.
The remaining term is the parameter-gradient formula from the chain rule.

This cancellation applies at each forward prediction during optimization.
The condition $\partial\mathcal L/\partial u=0$ selects the adjoint even when the parameter gradient is nonzero.
At an unconstrained interior optimum, stationarity with respect to the parameters is an additional condition.

### The finite-dimensional geometry

Consider minimizing $f(x,y)=x^2+y^2$ subject to $g(x,y)=x+y-1=0$.
Substitution gives $f(x,1-x)=2x^2-2x+1$, whose minimum is at $x=y=1/2$.
The figure shows the objective level curve tangent to the feasible line at this point.

![Objective contours meet the constraint at the closest feasible point, where their normal vectors are parallel.](figs/adjoint-constraint-geometry.svg)

*At the constrained minimum, $\nabla f=\lambda\nabla g$.
The point $(1/2,1/2)$ has multiplier $\lambda=1$ and objective $f=1/2$.*

The Lagrangian $\mathcal L=f-\lambda g$ gives

$$
2x-\lambda=0,\qquad 2y-\lambda=0,\qquad x+y-1=0.
$$

The multiplier enforces a relation between the objective and constraint gradients.
In a simulation, the state has many components and its governing equations supply many constraints.
The vector of multipliers is the adjoint state.

## 5. Identify heat sources on a discrete rod

A source parameter enters a heat balance differently from a conductance.
To see the resulting gradient, consider the nondimensional rod problem

$$
-\frac{d^2u}{dx^2}=s(x),\qquad 0<x<1,\qquad u(0)=u(1)=0.
$$

The endpoints have prescribed zero temperature.
Choose interior nodes $x_1=1/3$, $x_2=2/3$ and spacing $h=1/3$.
Centered differences give

$$
\frac{2u_j-u_{j-1}-u_{j+1}}{h^2}=s(x_j).
$$

Define the scaled sources $b_j=h^2s(x_j)$.
The two interior balances become

$$
\underbrace{\begin{bmatrix}2&-1\\-1&2\end{bmatrix}}_K
\begin{bmatrix}u_1\\u_2\end{bmatrix}
=\begin{bmatrix}b_1\\b_2\end{bmatrix}.
$$

Start from $b=(3,0)^T$.
The forward solution is $u=(2,1)^T$, and a sensor at node 2 has target value $4$.
Thus the loss and its state gradient are

$$
J=\frac12(u_2-4)^2=\frac92,\qquad
e=\begin{bmatrix}0\\-3\end{bmatrix}.
$$

![A rod with two interior source parameters and a sensor at the second node, beside the signed source derivatives.](figs/adjoint-discrete-rod.svg)

*The current scaled sources are $(3,0)$ and the temperatures are $(2,1)$.
The derivatives $(-1,-2)$ predict that increasing either source reduces the loss, with a larger first-order effect at node 2 for equal scaled-source changes.*

### The source gradient is the adjoint

The residual is now $R(u,b)=Ku-b$.
Differentiating at fixed $K$ gives $K\,du=db$, and the loss differential is

$$
dJ=e^Tdu=e^TK^{-1}db.
$$

Define the adjoint through $K^T\lambda=e$ as before.
Then

$$
dJ=\lambda^Tdb,\qquad
\boxed{\nabla_bJ=\lambda.}
$$

The negative sign in $R_b=-I$ makes the source gradient positive $\lambda$ under the convention $\mathcal L=J-\lambda^TR$.
For this example,

$$
\lambda=\begin{bmatrix}-1\\-2\end{bmatrix}.
$$

Direct differentiation gives $\partial u/\partial b_1=(2,1)^T/3$ and $\partial u/\partial b_2=(1,2)^T/3$.
Their contractions with $e$ give the same derivatives $-1$ and $-2$.
If the parameters are the unscaled nodal sources $s_j$, the chain rule instead gives $\partial J/\partial s_j=h^2\lambda_j$.

With step size $\eta=1/2$, the scaled-source update gives

$$
b^{\rm new}=\begin{bmatrix}3.5\\1\end{bmatrix},\qquad
u^{\rm new}=\begin{bmatrix}8/3\\11/6\end{bmatrix},\qquad
J^{\rm new}=\frac{169}{72}\approx2.3472.
$$

The loss decreases from $4.5$.
The sensor prediction is $u_2=(b_1+2b_2)/3$, so every pair satisfying $b_1+2b_2=12$ matches the observation.
The adjoint supplies a derivative even when the inverse solution is nonunique.

## 6. A continuous source gradient

The continuous rod uses the same forward equation, but now suppose an entire target field is available.
This observation model differs from the single sensor in the discrete example.
The objective is

$$
J(u)=\frac12\int_0^1\bigl(u(x)-u_{\rm target}(x)\bigr)^2\,dx.
$$

A source perturbation $\delta s$ causes a state perturbation satisfying

$$
-\delta u''=\delta s,\qquad \delta u(0)=\delta u(1)=0.
$$

The first-order change in the objective is

$$
\delta J=\int_0^1(u-u_{\rm target})\,\delta u\,dx.
$$

The unknown state perturbation appears in this expression.
To eliminate it, multiply its governing equation by a function $\lambda$ and integrate by parts twice,

$$
\begin{aligned}
\int_0^1\lambda\,\delta s\,dx
&=\int_0^1\lambda(-\delta u'')\,dx\\
&=\left[-\lambda\,\delta u'\right]_0^1
  +\int_0^1\lambda'\,\delta u'\,dx\\
&=\left[-\lambda\,\delta u'+\lambda'\,\delta u\right]_0^1
  +\int_0^1(-\lambda'')\,\delta u\,dx.
\end{aligned}
$$

The prescribed temperatures imply $\delta u=0$ at both endpoints.
Their derivatives $\delta u'$ can still vary, so the remaining term $-\lambda\delta u'$ vanishes when $\lambda=0$ at both endpoints.
This boundary calculation determines the homogeneous adjoint boundary conditions.

Choose the adjoint to satisfy

$$
-\lambda''=u-u_{\rm target},\qquad \lambda(0)=\lambda(1)=0.
$$

The integral above then equals $\delta J$.
Consequently,

$$
\delta J=\int_0^1\lambda(x)\,\delta s(x)\,dx,
\qquad
\boxed{\frac{\delta J}{\delta s}(x)=\lambda(x).}
$$

This is the functional gradient in the $L^2$ inner product.
Its values describe the effect of spatial source perturbations on the objective.
A different choice of inner product would give a different gradient representation of the same differential.

For a point sensor at $x_s$, the adjoint right-hand side becomes $(u(x_s)-d)\delta(x-x_s)$ in the distributional formulation.
The full-field loss above instead produces a distributed error source.
In either case, the adjoint depends on the observation operator and its weights.

### An analytic example

Set $s(x)=2$ and $u_{\rm target}(x)=2x(1-x)$.
The current state is $u(x)=x(1-x)$, so

$$
u-u_{\rm target}=-x(1-x),\qquad J=\frac1{60}.
$$

The adjoint equation gives $\lambda''=x-x^2$.
Integrating twice and imposing the endpoint conditions produces

$$
\lambda(x)=\frac{x^3}{6}-\frac{x^4}{12}-\frac{x}{12}.
$$

The figure follows the current state through its error to the source gradient.
The gradient is negative throughout the interior.
An increase of the source there therefore decreases the loss to first order.

![The analytic rod temperature and target, their negative error, and the resulting negative adjoint source gradient.](figs/adjoint-continuous-rod.svg)

*The current source is $s=2$, while the target requires $s=4$.
The midpoint gradient is $\lambda(1/2)=-5/192\approx-0.02604$.
The prescribed endpoint temperatures and the adjoint both vanish at the ends.*

An independent check restricts the source to a constant amplitude $s(x)=a$.
The forward solution is $u(x;a)=\frac a2x(1-x)$, and direct integration gives

$$
J(a)=\frac{(a-4)^2}{240},\qquad J'(2)=-\frac1{60}.
$$

The adjoint gives the same scalar derivative by integrating the functional gradient,

$$
\frac{dJ}{da}=\int_0^1\lambda(x)\frac{\partial s}{\partial a}\,dx
=\int_0^1\lambda(x)\,dx=-\frac1{60}.
$$

A general parameterization $s(x;\theta)$ uses the same relation with $\partial s/\partial\theta_i$ inside the integral.
The adjoint field is computed once at the current source.
Each parameter derivative then follows by integrating against its source perturbation.

## 7. A conductivity field uses spatial gradients

The shared-wall derivative involved a forward difference multiplied by an adjoint difference.
A spatially varying conductivity has the continuous version of that structure.
Consider the steady equation on a domain $\Omega$ with prescribed homogeneous Dirichlet temperatures,

$$
R(u,k)=-\nabla\cdot(k(x)\nabla u)-f=0,\qquad u|_{\partial\Omega}=0.
$$

Assume positive scalar conductivity and an objective that depends on $k$ only through $u$.
Let $e$ denote its state derivative, so $\delta J=\langle e,\delta u\rangle$.
The adjoint solves

$$
-\nabla\cdot(k\nabla\lambda)=e,\qquad \lambda|_{\partial\Omega}=0.
$$

At fixed $u$, a conductivity perturbation gives $R_k[\delta k]=-\nabla\cdot(\delta k\nabla u)$.
The adjoint eliminates $\delta u$, leaving

$$
\begin{aligned}
\delta J
&=-\int_\Omega\lambda\,R_k[\delta k]\,dx\\
&=\int_\Omega\lambda\,\nabla\cdot(\delta k\nabla u)\,dx\\
&=-\int_\Omega\delta k\,\nabla u\cdot\nabla\lambda\,dx.
\end{aligned}
$$

The boundary term vanishes because $\lambda=0$ there.
The conductivity gradient density is therefore

$$
\boxed{\frac{\delta J}{\delta k}=-\nabla u\cdot\nabla\lambda.}
$$

Aligned forward and adjoint gradients give a negative conductivity derivative.
Opposed gradients give a positive derivative, and perpendicular gradients give zero first-order sensitivity.
The signed derivative determines the direction of a local conductivity update.

![Computed forward temperature, signed adjoint field, and signed local conductivity derivatives for a square diffusion problem.](figs/adjoint-conductivity-fields.svg)

*The square has zero boundary temperature, a source near the upper left, and a sensor near the lower right.
The sensor target is twice the current prediction, so its error and the adjoint are negative.
The last panel shows derivatives with respect to the nodal conductivity parameters of a conservative grid model.
Green is positive and pink is negative, with zero at the dark midpoint.
Every plotted derivative is checked against a separate finite-difference perturbation.*

The figure uses an $11\times11$ interior grid and arithmetic means of adjacent nodal conductivities on each edge.
For an edge with conductance $k_e$, the discrete derivative is $-(u_i-u_j)(\lambda_i-\lambda_j)$.
Each nodal conductivity derivative receives half of each incident-edge contribution under this averaging rule.

The forward field, the adjoint field, and the parameter derivative have distinct roles.
The derivative formula follows from how the unknown enters the governing equation.
For a source it is $\lambda$, for a wall conductance it is a product of differences, and for a conductivity field it is a dot product of spatial gradients.

## 8. The general residual formula

The examples differ in their parameter derivatives while sharing the same chain-rule calculation.
Let a differentiable simulator satisfy $R(u,\theta)=0$, and let $J(u,\theta)$ be a scalar objective.
Assume the state Jacobian $R_u$ is invertible at the current solution.

Differentiating the residual gives

$$
R_u\,du+R_\theta\,d\theta=0.
$$

The objective differential is

$$
dJ=(\nabla_uJ)^Tdu+(\nabla_\theta^{\rm partial}J)^T d\theta.
$$

Choose the adjoint through the transposed state Jacobian,

$$
\boxed{R_u^T\lambda=\nabla_uJ.}
$$

Substituting the differentiated residual into the objective differential gives

$$
\boxed{\nabla_\theta^{\rm total}J
=\nabla_\theta^{\rm partial}J-R_\theta^T\lambda.}
$$

The partial derivative accounts for explicit parameter dependence, including regularization.
The residual derivative $R_\theta$ holds the state fixed.
The product $R_\theta^T\lambda$ can be evaluated without storing a full parameter Jacobian.

| Unknown | Forward equation | Adjoint equation | Gradient for $\mathcal L=J-\lambda^TR$ |
|---|---|---|---|
| Room conductances $k_i$ | $K(k)u=q$ | $K^T\lambda=e$ | $-\lambda^TK_i u$ |
| Scaled rod sources $b$ | $Ku=b$ | $K^T\lambda=e$ | $\lambda$ |
| Continuous source $s$ | $-u''=s$ | $-\lambda''=u-u_{\rm target}$ | $\lambda(x)$ in $L^2$ |
| Conductivity $k(x)$ | $-\nabla\cdot(k\nabla u)=f$ | $-\nabla\cdot(k\nabla\lambda)=e$ | $-\nabla u\cdot\nabla\lambda$ in $L^2$ |

For one scalar objective, the adjoint needs one additional linear solve after the forward state is available.
This objective may combine many sensor measurements.
Separate objective gradients can require separate adjoints, and total work still depends on the state and parameter dimensions.

For a nonlinear residual, the forward state may require several nonlinear iterations.
The adjoint then uses the linearized state Jacobian at the converged state.
The number of adjoint solves does not establish inverse uniqueness, optimizer convergence, or model accuracy.

Time-dependent simulators apply the same chain rule to a sequence of state updates.
The adjoint recurrence propagates objective derivatives through the transposed update Jacobians in reverse time order.
This connects the steady examples to [reverse-mode automatic differentiation](../06-ad/06-ad.ipynb) and the [neural ODE lesson](neural-ode.ipynb).

## 9. Verify the derivatives

The code below compares direct sensitivities, adjoints, and central finite differences for the room and discrete-rod examples.
It also checks the updated losses.
The [figure-generation script](figs/src/generate_adjoint_figures.py) additionally verifies the continuous example and every conductivity derivative in the square-grid figure, with values recorded in its [report](figs/src/generate_adjoint_figures-report.txt).

```python
import numpy as np


def room_matrix(k):
    k1, k2, k3 = k
    return np.array([[k1 + k2, -k2], [-k2, k2 + k3]])


def central_difference(loss, p, eps=1e-5):
    basis = np.eye(len(p))
    return np.array([
        (loss(p + eps * v) - loss(p - eps * v)) / (2 * eps)
        for v in basis
    ])


k = np.ones(3)
K = room_matrix(k)
u = np.linalg.solve(K, [30., 0.])
e = np.array([0., u[1] - 15.])
K_derivatives = np.array([
    [[1., 0.], [0., 0.]],
    [[1., -1.], [-1., 1.]],
    [[0., 0.], [0., 1.]],
])

# Each direct state sensitivity has its own right-hand side.
g_direct = np.array([
    e @ np.linalg.solve(K, -Ki @ u) for Ki in K_derivatives
])

# One adjoint solve supplies every conductance derivative.
lam = np.linalg.solve(K.T, e)
g_adjoint = np.array([-lam @ Ki @ u for Ki in K_derivatives])


def room_loss(p):
    state = np.linalg.solve(room_matrix(p), [30., 0.])
    return 0.5 * (state[1] - 15.)**2


g_fd = central_difference(room_loss, k)
np.testing.assert_allclose(g_direct, g_adjoint)
np.testing.assert_allclose(g_fd, g_adjoint, rtol=1e-7)
np.testing.assert_allclose(room_loss(k - 0.005 * g_adjoint), 2.)
print("Room gradient:", g_adjoint)

# The rod reuses this K but places the unknowns on the right-hand side.
b = np.array([3., 0.])
u = np.linalg.solve(K, b)
e = np.array([0., u[1] - 4.])
g_adjoint = np.linalg.solve(K.T, e)
g_direct = np.linalg.solve(K, np.eye(2)).T @ e


def rod_loss(p):
    return 0.5 * (np.linalg.solve(K, p)[1] - 4.)**2


g_fd = central_difference(rod_loss, b)
np.testing.assert_allclose(g_direct, g_adjoint)
np.testing.assert_allclose(g_fd, g_adjoint, rtol=1e-7)
np.testing.assert_allclose(rod_loss(b - 0.5 * g_adjoint), 169 / 72)
print("Rod gradient:", g_adjoint)
```
