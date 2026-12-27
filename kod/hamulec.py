"""Ostatni test przed skutkiem. Obowiązuje tylko w wątku bieżącej akcji."""
from contextlib import contextmanager
from contextvars import ContextVar

_test = ContextVar("sprawdz_przed_ruchem", default=None)


def sprawdz():
    test = _test.get()
    if test:
        test()


@contextmanager
def pilnuj(test):
    token = _test.set(test)
    try:
        sprawdz()
        yield
    finally:
        _test.reset(token)
