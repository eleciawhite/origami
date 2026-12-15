"""Analytic half-kernels approximated with error-bounded cubic Hermite pieces."""
from dataclasses import dataclass
import math

import numpy as np

from ..geometry import Segment


def positive(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} must be a positive finite number')
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be a positive finite number')
    return value


@dataclass
class Kernel:
    kind: str = 'agnesi'
    width: float = 1.0
    height: float = 0.4
    angle_degrees: float = 180.0
    sigma: float = 0.5
    control_points: object = None

    def __post_init__(self):
        self.width = positive(self.width, 'kernel.width')
        self.height = positive(self.height, 'kernel.height')
        self.angle_degrees = positive(self.angle_degrees, 'kernel.angle_degrees')
        self.sigma = positive(self.sigma, 'kernel.sigma')
        if self.kind not in ('agnesi', 'gaussian', 'bezier'):
            raise ValueError('kernel.type must be agnesi, gaussian, or bezier')
        if self.kind == 'bezier':
            p = np.asarray(self.control_points, dtype=float)
            if (p.shape != (4, 2) or not np.isfinite(p).all()
                    or not np.allclose(p[0], (0, 0)) or not np.allclose(p[-1], (1, 1))
                    or np.any(np.diff(p[:, 0]) < 0) or np.any(p < 0) or np.any(p > 1)):
                raise ValueError('Bezier control_points must be four normalized points from [0,0] to [1,1], monotone in x and inside the unit square')
            self.control_points = p
        elif self.control_points is not None:
            raise ValueError('control_points is only used by a bezier kernel')

    def evaluate(self, t):
        """Return y and dy/dt on the rising half, 0 <= t <= 1."""
        if self.kind == 'agnesi':
            q = 2.5 * self.width / math.radians(self.angle_degrees)
            z = q * (1 - t)
            # Algebraically normalized form avoids subtracting almost equal values.
            y = self.height * (1 - (1-t)**2) / (1 + z*z)
            derivative = self.height * 2*(1-t)*(1+q*q) / (1+z*z)**2
            return y, derivative
        if self.kind == 'gaussian':
            s = 2 * self.sigma
            e = math.exp(-((1-t)/s)**2 / 2)
            norm = -math.expm1(-1 / (2*s*s))
            # expm1 keeps broad Gaussian kernels numerically well conditioned.
            y = self.height * (math.expm1(-((1-t)/s)**2 / 2) + norm) / norm
            return y, self.height * e * (1-t) / (s*s*norm)
        raise ValueError('A custom Bezier kernel is already a geometric curve')

    def fourth_derivative_bound(self, a, b):
        if self.kind == 'agnesi':
            q = 2.5 * self.width / math.radians(self.angle_degrees)
            # f(z)=1/(1+z^2); partial fractions give |f''''| <= 24/(1+z^2)^(5/2).
            return self.height * 24*q*q*(1+q*q) / (1+(q*(1-b))**2)**2.5
        s = 2 * self.sigma
        norm = -math.expm1(-1 / (2*s*s))
        # |(u^4-6u^2+3) exp(-u^2/2)| < 10 for real u.
        return self.height * 10 / (s**4 * norm)

    def half(self, tolerance):
        if self.kind == 'bezier':
            return [Segment(self.control_points * (self.width/2, self.height))]
        result = []

        def fit(a, b, depth=0):
            dt = b - a
            if self.fourth_derivative_bound(a, b) * dt**4 / 384 > tolerance:
                if depth >= 24:
                    raise ValueError('Kernel is too sharp for the requested tolerance; increase tolerance or broaden the kernel')
                fit(a, (a+b)/2, depth+1)
                fit((a+b)/2, b, depth+1)
                return
            ya, da = self.evaluate(a)
            yb, db = self.evaluate(b)
            x = self.width / 2
            result.append(Segment([(a*x, ya), ((a+dt/3)*x, ya+dt*da/3),
                                   ((b-dt/3)*x, yb-dt*db/3), (b*x, yb)]))
        fit(0., 1.)
        return result

    def motif(self, symbol, tolerance):
        k = self.half(tolerance)
        reverse = [Segment(s.points[::-1] * (-1, 1) + (self.width/2, 0)) for s in k[::-1]]
        def transform(parts, sy=1, dy=0, dx=0):
            return [s.transformed(np.diag([1, sy]), (dx, dy)) for s in parts]
        if symbol in 'AaUu':
            base = k + transform(reverse, dx=self.width/2)
            dy = -self.height if symbol in 'au' else 0
            base = transform(base, dy=dy)
            return transform(base, sy=-1) if symbol in 'Uu' else base
        if symbol in 'Bb':
            base = transform(reverse, sy=-1) + transform(k, dx=self.width/2)
        else:
            base = transform(k, dy=-self.height) + transform(reverse, sy=-1, dy=self.height, dx=self.width/2)
        if symbol in 'bc':
            base = [Segment(s.points[::-1] * (-1, 1) + (self.width, 0)) for s in base[::-1]]
        return base
