"""Use the bundled learning kernel, including when installed from a wheel."""

from itime.learning import learning_kernel


def learning_engine():
    return learning_kernel
