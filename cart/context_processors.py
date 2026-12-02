from .cart import Cart


def cart(request):
    # Lines are loaded lazily — pages that never render the drawer contents
    # only pay for reading the session.
    return {"cart": Cart(request)}
