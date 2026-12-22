import numpy as np
import numpy.typing as npt

# Short names for the two array types used in world generation
IntArray = npt.NDArray[np.int64]
FloatArray = npt.NDArray[np.float64]

def _lattice(ix : IntArray, iy : IntArray, seed : int):
    # Returns a number from 0 to 1 for each lattice point (ix, iy).
    # This is a "hash": it scrambles the position and seed into something that
    # looks random, but is always the same for the same inputs. That means we
    # never have to store the grid, no matter how big the world is.

    # Mix x, y and the seed together. The big constants just scramble bits well.
    h = ix.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
    h ^= iy.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)
    h ^= np.uint64((seed * 0x165667B19E3779F9) % 2**64)

    # Scramble further, so neighboring points don't get similar values
    h ^= h >> np.uint64(30)
    h *= np.uint64(0xBF58476D1CE4E5B9)
    h ^= h >> np.uint64(27)
    h *= np.uint64(0x94D049BB133111EB)
    h ^= h >> np.uint64(31)

    # Turn the huge integer into a decimal from 0 to 1
    return (h >> np.uint64(11)).astype(np.float64) / 2**53

def periodic_noise(xs : IntArray, ys : IntArray, world_w : int, world_h : int, cells_x : int , cells_y : int, seed : int):
    # One layer of noise for the tiles at (xs, ys). These are NumPy arrays,
    # so a whole chunk is calculated at once.
    #   world_w, world_h: world size in tiles
    #   cells_x, cells_y: number of lattice cells across the world

    # Convert tile position to lattice position. np.mod wraps it first,
    # so tile -1 is treated as the last tile in the world.
    gx : FloatArray = np.mod(xs, world_w) / world_w * cells_x
    gy : FloatArray = np.mod(ys, world_h) / world_h * cells_y

    # Whole part = which cell we're in. Fraction = how far across that cell.
    fx, fy = np.floor(gx), np.floor(gy)
    tx, ty = gx - fx, gy - fy

    # "Smoothstep" eases the blend so cell borders don't look like creases
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)

    # The lattice points on each side of the cell. The % is what makes the
    # world wrap: the point after the last one is the first one.
    x0, y0 = fx.astype(np.int64) % cells_x, fy.astype(np.int64) % cells_y
    x1, y1 = (x0 + 1) % cells_x, (y0 + 1) % cells_y

    # Blend left to right along the top and bottom, then blend those two
    top = _lattice(x0, y0, seed) * (1 - tx) + _lattice(x1, y0, seed) * tx
    bottom = _lattice(x0, y1, seed) * (1 - tx) + _lattice(x1, y1, seed) * tx
    return top * (1 - ty) + bottom * ty

def fractal_noise(xs : IntArray, ys : IntArray, world_w : int, world_h : int, cells : int, seed : int, octaves : int):
    # Stacks several layers ("octaves") of noise. The first gives the large
    # shapes, and each later one adds detail at half the size and strength.
    total, strength_sum = 0, 0
    for i in range(octaves):
        n = cells * 2 ** i      # twice as many cells each time = smaller features
        strength = 0.5 ** i     # 1, 0.5, 0.25, ...
        seed + i # gives each layer a different pattern
        total = total + strength * periodic_noise(xs, ys, world_w, world_h, n, n, seed + i)
        strength_sum += strength
    return total / strength_sum  # scale back to the 0 to 1 range