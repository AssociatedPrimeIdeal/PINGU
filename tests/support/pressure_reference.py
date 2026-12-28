from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.sparse import bmat, csr_matrix, diags
from scipy.sparse.linalg import spsolve


RHO, MU, BULK = 1060., .004, .15
HALF_MM, BEND_MM = 12.5, 24.
AMPLITUDE = {"straight": 0., "stenosis": -.25, "dilation": .5}


def wall(kind, axial_mm):
    x = np.clip(axial_mm/HALF_MM, -1., 1.) * np.pi
    a = AMPLITUDE[kind]
    return 1 + .5*a*(1+np.cos(x)), -.5*a*np.pi/HALF_MM*np.sin(x)


def _lagrange(t, degree):
    if degree == 1:
        return np.stack((1-t, t), axis=-1)
    return np.stack(((1-t)*(1-2*t), 4*t*(1-t), t*(2*t-1)), axis=-1)


def _slope(t):
    return np.stack((4*t-3, 4-8*t, 4*t-1), axis=-1)


def _product(a, b):
    return (a[..., :, None]*b[..., None, :]).reshape(len(a), -1)


def _matrix(i, j, degree, shape, values):
    k = np.arange(degree+1)
    stride = degree*shape[1]+1
    idx = ((degree*i[:, None, None]+k[None, :, None])*stride
           + degree*j[:, None, None] + k[None, None, :])
    n = len(i)
    cols = np.prod(np.array(shape)*degree+1)
    return csr_matrix((values.ravel(), idx.ravel(), np.arange(n+1)*len(k)**2), shape=(n, cols))


def _quadrature(kind, radius, shape):
    q, weights = np.polynomial.legendre.leggauss(4)
    q = (q+1)/2
    i, j, a, b = np.indices((*shape, 4, 4)).reshape(4, -1)
    u, v = q[a], q[b]
    x, y = (i+u)/shape[0], (j+v)/shape[1]
    if kind == 'bend':
        x, y = 2*x-1, 2*y-1
        f, g = np.sqrt(1-y*y/2), np.sqrt(1-x*x/2)
        r = BEND_MM/radius + x*f
        rx, ry = 2*f, -x*y/f
        zx, zy = -x*y/g, 2*g
    else:
        length = 6*HALF_MM/radius
        rad, slope = wall(kind, (6*y-2)*HALF_MM)
        r = x*rad
        rx, ry = rad, x*slope*radius*length
        zx, zy = 0., length
    det = rx*zy-ry*zx
    assert np.all(det > 0)
    weight = weights[a]*weights[b]*det*r/(4*np.prod(shape))
    X, Y = _lagrange(u, 2), _lagrange(v, 2)
    dx = _product(_slope(u), Y)*shape[0]
    dy = _product(X, _slope(v))*shape[1]
    dr = dx*(zy/det)[:, None] - dy*(zx/det)[:, None]
    dz = dy*(rx/det)[:, None] - dx*(ry/det)[:, None]
    H, Dr, Dz = [_matrix(i, j, 2, shape, vals) for vals in (_product(X, Y), dr, dz)]
    P = _matrix(i, j, 1, shape, _product(_lagrange(u, 1), _lagrange(v, 1)))
    return H, Dr, Dz, P, weight, r


@dataclass
class SteadyReference:
    kind: str
    radius: float
    shape: tuple
    velocity: np.ndarray
    pressure: np.ndarray
    angular_drive: float
    residual: float
    bend_flux: float = 0.

    def evaluate(self, a, b):
        x, y = np.clip(a, 0, 1)*self.shape[0], np.clip(b, 0, 1)*self.shape[1]
        i = np.minimum(x.astype(int), self.shape[0]-1)
        j = np.minimum(y.astype(int), self.shape[1]-1)
        velocity = np.zeros((len(x), self.velocity.shape[-1]))
        pressure = np.zeros(len(x))
        for d in (1, 2):
            X, Y = _lagrange(x-i, d), _lagrange(y-j, d)
            for k in range(d+1):
                for l in range(d+1):
                    w = X[:, k]*Y[:, l]
                    if d == 1:
                        pressure += self.pressure[i+k, j+l]*w
                    else:
                        velocity += self.velocity[2*i+k, 2*j+l]*w[:, None]
        return velocity*BULK, pressure*self.pressure_unit

    @property
    def pressure_unit(self):
        return MU*BULK/(self.radius*.001)

    def cuts(self):
        q, w = np.polynomial.legendre.leggauss(5)
        n = self.shape[0]
        a = (np.arange(n)[:, None] + .5*(q+1)).ravel()/n
        weights = np.tile(.5*w/n, n)
        s = np.array([-HALF_MM, 0., HALF_MM])
        if self.kind == 'bend':
            return -s/self.radius*self.angular_drive*self.pressure_unit, np.full(3, self.bend_flux)
        pressures, flows = [], []
        for axial in s:
            v, p = self.evaluate(a, np.full_like(a, (axial/HALF_MM+2)/6))
            area = np.pi*(self.radius*wall(self.kind, axial)[0])**2
            pressures.append((2*a*weights) @ p)
            flows.append(area*((2*a*weights) @ v[:, 1]))
        return np.array(pressures), np.array(flows)


@lru_cache(maxsize=32)
def solve_steady(kind, diameter=8., mesh=12):
    if kind not in (*AMPLITUDE, 'bend') or diameter <= 0 or mesh < 3:
        raise ValueError('Expected a valid tube, positive diameter and mesh >= 3')
    radius = diameter/2
    bend = kind == 'bend'
    shape = (2*mesh, 2*mesh) if bend else (mesh, 12*mesh)
    H, Dr, Dz, P, weight, r = _quadrature(kind, radius, shape)
    n, m = H.shape[1], P.shape[1]
    nv = 3 if bend else 2
    W = diags(weight)
    T = H.T @ W
    Hr = diags(1/r) @ H
    lap = Dr.T @ W @ Dr + Dz.T @ W @ Dz
    radial = lap + Hr.T @ W @ Hr
    grad_r, grad_z = -(Dr+Hr).T @ W @ P, -Dz.T @ W @ P
    if bend:
        load = csr_matrix((-T @ (BEND_MM/radius/r))[:, None])
    size = nv*n+m+int(bend)
    state = np.zeros(size)
    fixed = np.zeros(size, bool)
    u = state[:nv*n].reshape(nv, n)
    prescribed = fixed[:nv*n].reshape(nv, n)
    x, y = np.indices(tuple(2*np.array(shape)+1)).reshape(2, -1)
    if bend:
        prescribed[:, (x==0)|(y==0)|(x==2*shape[0])|(y==2*shape[1])] = True
        fixed[3*n] = True
    else:
        prescribed[0, x==0] = True
        prescribed[:, (x==2*shape[0])|(y==0)] = True
        u[1, y==0] = 2*(1-(x[y==0]/(2*shape[0]))**2)
    free = np.flatnonzero(~fixed)
    rhs = np.zeros(size)
    if bend:
        rhs[-1] = -np.pi*BEND_MM/radius

    def equations(re):
        vr, vz = H @ u[0], H @ u[1]
        adv = re*T @ (diags(vr) @ Dr + diags(vz) @ Dz)
        mat = [[radial+adv, None], [None, lap+adv]]
        if bend:
            vt = H @ u[2]
            mat[0].append(-re*T @ diags(vt) @ Hr)
            mat[1].append(None)
            mat.append([None, None, radial+adv+re*T @ diags(vr) @ Hr])
        block = [row+[g] for row, g in zip(mat, [grad_r, grad_z, None])]
        block.append([grad_r.T, grad_z.T]+[None]*(nv-1))
        if bend:
            for row, f in zip(block, (None, None, load, None)):
                row.append(f)
            block.append([None, None, load.T, None, None])
        residual = (bmat(block, format='csr') @ state - rhs)[free]
        if re:
            for k in range(nv):
                for j, D in enumerate((Dr, Dz)):
                    a = D @ u[k]
                    if bend and k == 2 and j == 0:
                        a += vt/r
                    block[k][j] = re*T @ diags(a) @ H + (0 if block[k][j] is None else block[k][j])
            if bend:
                block[0][2] *= 2
        return residual, bmat(block, format='csr')[free, :][:, free]

    reynolds = RHO*BULK*radius*.001/MU
    for scale in ((0., .1, .35, .7, 1.) if bend else (0., .4, 1.)):
        for iteration in range(16):
            res, jac = equations(scale*reynolds)
            norm = np.linalg.norm(res, ord=np.inf)
            if not np.isfinite(norm):
                raise RuntimeError('Non-finite Navier-Stokes residual')
            if norm < 1e-9:
                break
            state[free] -= spsolve(jac, res)
        else:
            raise RuntimeError(f'Newton solve failed for {kind}, Re fraction {scale}, residual {norm}')
    velocity = u.T.reshape(*(2*np.array(shape)+1), nv)
    pressure = state[nv*n:nv*n+m].reshape(*(np.array(shape)+1))
    flux = 0.
    if bend:
        area_weights = weight/r
        pressure -= (area_weights @ (P @ pressure.ravel())) / area_weights.sum()
        flux = float(area_weights @ (H @ u[2]))*BULK*radius**2
    return SteadyReference(kind, radius, shape, velocity, pressure, state[-1] if bend else 0., norm, flux)
