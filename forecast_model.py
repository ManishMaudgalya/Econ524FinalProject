"""Estimation and exact predictive distributions for the two-state NFCI model."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq, minimize
from scipy.special import expit, logsumexp, ndtr


LOG_TWO_PI = np.log(2 * np.pi)


@dataclass(frozen=True)
class ModelSpec:
    name: str
    mean_gap: str
    ridge: float = 0.0
    time_varying: bool = True
    omitted_predictor: int | None = None


@dataclass(frozen=True)
class RegimeFit:
    spec: ModelSpec
    intercepts: np.ndarray
    slopes: np.ndarray
    means: np.ndarray
    phi: float
    sigmas: np.ndarray
    raw: np.ndarray
    log_likelihood: float
    objective: float
    converged_starts: int

    def transition(self, predictors):
        stress = expit(self.intercepts + self.slopes @ predictors)
        return np.column_stack((1.0 - stress, stress))

    def filter(self, y, z):
        log_kernel = _log_kernel(self.raw, y, z[1:])[0]
        return np.exp(_forward(log_kernel)[0])


def _unpack(theta):
    means = np.array([theta[14], theta[14] + theta[15]])
    phi = np.tanh(theta[16])
    log_sigmas = theta[17] + np.array([0.0, theta[18]])
    return means, phi, log_sigmas


def _log_kernel(theta, y, z):
    means, phi, log_sigmas = _unpack(theta)
    eta = z @ theta[2:14].reshape(2, 6).T + theta[:2]
    log_transition = -np.logaddexp(0.0, np.stack((eta, -eta), axis=2))
    previous_deviation = y[:-1, None] - means
    errors = y[1:, None, None] - means[None, None, :] - phi * previous_deviation[:, :, None]
    inverse_variance = np.exp(-2.0 * log_sigmas)
    standardized_square = errors**2 * inverse_variance
    log_density = -0.5 * (LOG_TWO_PI + standardized_square) - log_sigmas
    return log_transition + log_density, eta, errors * inverse_variance, standardized_square, previous_deviation


def _forward(log_kernel):
    """Filter using log probabilities; rows and columns index the old and new state."""
    alpha = np.empty((len(log_kernel) + 1, 2))
    scales = np.empty(len(log_kernel))
    alpha[0] = -np.log(2.0)
    for t, (calm_row, stress_row) in enumerate(log_kernel):
        a, b = alpha[t]
        calm = np.logaddexp(a + calm_row[0], b + stress_row[0])
        stress = np.logaddexp(a + calm_row[1], b + stress_row[1])
        scales[t] = np.logaddexp(calm, stress)
        alpha[t + 1] = calm - scales[t], stress - scales[t]
    return alpha, scales


def _objective(theta, y, z, ridge):
    kernel, eta, scaled_errors, squares, previous_deviation = _log_kernel(theta, y, z)
    alpha, scales = _forward(kernel)
    beta = np.zeros_like(alpha)
    for t in range(len(kernel) - 1, -1, -1):
        calm_row, stress_row = kernel[t]
        a, b = beta[t + 1]
        beta[t, 0] = np.logaddexp(calm_row[0] + a, calm_row[1] + b) - scales[t]
        beta[t, 1] = np.logaddexp(stress_row[0] + a, stress_row[1] + b) - scales[t]
    # The expected complete-data score is the gradient of the observed log likelihood.
    posterior_pairs = np.exp(
        alpha[:-1, :, None] + kernel + beta[1:, None, :] - scales[:, None, None]
    )
    transition_score = posterior_pairs[:, :, 1] - posterior_pairs.sum(axis=2) * expit(eta)
    mean_score = posterior_pairs * scaled_errors
    scale_score = posterior_pairs * (squares - 1.0)
    phi = np.tanh(theta[16])
    gradient = np.empty(19)
    gradient[:2] = transition_score.sum(axis=0)
    gradient[2:14] = (transition_score.T @ z).ravel() - ridge * theta[2:14]
    gradient[14] = (1 - phi) * mean_score.sum()
    gradient[15] = mean_score[:, :, 1].sum() - phi * mean_score[:, 1, :].sum()
    gradient[16] = (1 - phi**2) * (mean_score * previous_deviation[:, :, None]).sum()
    gradient[17] = scale_score.sum()
    gradient[18] = scale_score[:, :, 1].sum()
    penalty = 0.5 * ridge * np.dot(theta[2:14], theta[2:14])
    return penalty - scales.sum(), -gradient


def fit_regime(spec, y, z, warm_start=None):
    minimum_gap = 0.25 if spec.mean_gap == "wide" else 0.0
    maximum_gap = 0.0 if spec.mean_gap == "shared" else 5.0
    slope_bounds = [
        (-10.0, 10.0) if spec.time_varying and index != spec.omitted_predictor else (0.0, 0.0)
        for index in range(6)
    ]
    bounds = [(-10.0, 10.0)] * 2 + slope_bounds * 2 + [
        (-5.0, 5.0), (minimum_gap, maximum_gap), (-4.0, 4.0), (-6.0, 0.5), (0.0, 5.0),
    ]
    scale = max(np.std(np.diff(y)), 0.03)
    starts = []
    for phi, gap, ratio, entry, stay in [
        (0.92, 0.10, 4.0, -3.5, 1.7),
        (0.65, 0.55, 2.0, -2.0, 2.2),
        (0.97, 0.30, 7.0, -4.5, 0.0),
    ]:
        theta = np.zeros(19)
        theta[:2] = entry, stay
        theta[14:] = np.quantile(y, 0.30), gap, np.arctanh(phi), np.log(scale / 2), np.log(ratio)
        starts.append(theta)
    if warm_start is not None:
        starts.append(warm_start)
    lower, upper = np.asarray(bounds).T
    results = [
        minimize(
            _objective, np.clip(theta, lower, upper), args=(y, z[1:], spec.ridge),
            jac=True, method="L-BFGS-B", bounds=bounds,
            options={"maxiter": 700, "ftol": 1e-10, "gtol": 1e-6},
        )
        for theta in starts
    ]
    converged = [result for result in results if result.success and np.isfinite(result.fun)]
    if not converged:
        raise RuntimeError(f"No converged start for {spec.name}: {[result.message for result in results]}")
    best = min(converged, key=lambda result: result.fun)
    theta = best.x
    means, phi, log_sigmas = _unpack(theta)
    penalty = 0.5 * spec.ridge * np.dot(theta[2:14], theta[2:14])
    return RegimeFit(
        spec=spec, intercepts=theta[:2], slopes=theta[2:14].reshape(2, 6),
        means=means, phi=phi, sigmas=np.exp(log_sigmas), raw=theta,
        log_likelihood=penalty - best.fun, objective=best.fun, converged_starts=len(converged),
    )


@dataclass(frozen=True)
class PredictiveDistribution:
    weights: np.ndarray
    means: np.ndarray
    variances: np.ndarray
    state_stress: float = np.nan

    @property
    def mean(self):
        return float(self.weights @ self.means)

    def negative_log_density(self, value):
        normal_log_density = -0.5 * (LOG_TWO_PI + np.log(self.variances) + (value - self.means)**2 / self.variances)
        return -float(logsumexp(normal_log_density, b=self.weights))

    def cdf(self, value):
        return float(self.weights @ ndtr((value - self.means) / np.sqrt(self.variances)))

    def probability_above(self, value):
        return float(self.weights @ ndtr((self.means - value) / np.sqrt(self.variances)))

    def quantile(self, probability):
        sd = np.sqrt(self.variances)
        return brentq(
            lambda value: self.cdf(value) - probability,
            np.min(self.means - 12 * sd), np.max(self.means + 12 * sd),
        )


def regime_forecast(fit, y, filtered, bridge, future, horizon):
    """Integrate over the unobserved origin month and all future state paths."""
    weights = filtered
    starting_state = ending_state = np.arange(2)
    variance = np.zeros(2)
    for transition in [bridge] + [future] * horizon:
        weights = (weights[:, None] * transition[ending_state]).ravel()
        starting_state = np.repeat(starting_state, 2)
        ending_state = np.tile(np.arange(2), len(ending_state))
        variance = np.repeat(fit.phi**2 * variance, 2) + fit.sigmas[ending_state]**2
    means = fit.means[ending_state] + fit.phi**(horizon + 1) * (y - fit.means[starting_state])
    weights = weights / weights.sum()
    return PredictiveDistribution(weights, means, variance, float(weights[ending_state == 1].sum()))


def fit_benchmarks(y):
    """Fit a Gaussian AR(1) and innovation scale for a no-change forecast."""
    previous, later = y[:-1], y[1:]
    phi = np.clip(np.cov(previous, later, ddof=0)[0, 1] / np.var(previous), -0.999, 0.999)
    intercept = np.mean(later - phi * previous)
    ar_variance = np.mean((later - intercept - phi * previous)**2)
    random_walk_variance = np.mean((later - previous)**2)
    return intercept, phi, ar_variance, random_walk_variance


def benchmark_forecasts(parameters, y, horizon):
    intercept, phi, ar_variance, random_walk_variance = parameters
    steps = horizon + 1
    ar_mean = phi**steps * y + intercept * np.sum(phi**np.arange(steps))
    ar_forecast_variance = ar_variance * np.sum(phi**(2 * np.arange(steps)))
    return {
        "ar1": PredictiveDistribution(np.ones(1), np.array([ar_mean]), np.array([ar_forecast_variance])),
        "persistence": PredictiveDistribution(np.ones(1), np.array([y]), np.array([steps * random_walk_variance])),
    }
