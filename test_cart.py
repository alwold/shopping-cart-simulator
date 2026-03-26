import pytest
from cart import Cart, CartItem


def test_add_item():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99)
    assert len(cart.items) == 1
    assert cart.items[0] == CartItem("Widget", 9.99, 1)


def test_add_item_default_quantity():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99)
    assert cart.items[0].quantity == 1


def test_add_item_custom_quantity():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99, quantity=3)
    assert cart.items[0].quantity == 3


def test_add_item_same_name_increments_quantity():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99, quantity=2)
    cart.add_item("Widget", 9.99, quantity=1)
    assert len(cart.items) == 1
    assert cart.items[0].quantity == 3


def test_remove_item():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99)
    cart.add_item("Gadget", 19.99)
    cart.remove_item("Widget")
    assert len(cart.items) == 1
    assert cart.items[0].name == "Gadget"


def test_remove_item_not_present_is_noop():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99)
    cart.remove_item("Nonexistent")
    assert len(cart.items) == 1


def test_checkout_empty_cart_raises():
    cart = Cart("a@example.com")
    with pytest.raises(ValueError, match="Cart is empty"):
        cart.checkout()


def test_checkout_subtotal():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 10.00, quantity=2)  # $20
    cart.add_item("Gadget", 5.00)               # $5
    order = cart.checkout()
    assert order.subtotal == 25.00


def test_checkout_no_discount_below_threshold():
    cart = Cart("a@example.com")
    cart.add_item("Item", 99.99)
    order = cart.checkout()
    assert order.discount == 0.0


def test_checkout_discount_at_threshold():
    cart = Cart("a@example.com")
    cart.add_item("Item", 100.01)
    order = cart.checkout()
    assert order.discount > 0


def test_checkout_loyalty_discount_is_10_percent():
    cart = Cart("a@example.com")
    cart.add_item("Item", 200.00)
    order = cart.checkout()
    assert order.discount == 20.00


def test_checkout_tax_applied_after_discount():
    cart = Cart("a@example.com")
    cart.add_item("Item", 200.00)
    order = cart.checkout(tax_rate=0.10)
    # discount: $20, discounted subtotal: $180, tax: $18
    assert order.discount == 20.00
    assert order.tax == 18.00
    assert order.total == 198.00


def test_checkout_no_discount_tax_on_full_subtotal():
    cart = Cart("a@example.com")
    cart.add_item("Item", 50.00)
    order = cart.checkout(tax_rate=0.10)
    assert order.discount == 0.0
    assert order.tax == 5.00
    assert order.total == 55.00


def test_checkout_customer_email_on_order():
    cart = Cart("customer@example.com")
    cart.add_item("Item", 10.00)
    order = cart.checkout()
    assert order.customer_email == "customer@example.com"


def test_checkout_items_on_order():
    cart = Cart("a@example.com")
    cart.add_item("Widget", 9.99, quantity=2)
    order = cart.checkout()
    assert order.items == [{"name": "Widget", "price": 9.99, "quantity": 2}]


def test_checkout_order_has_id_and_timestamp():
    cart = Cart("a@example.com")
    cart.add_item("Item", 10.00)
    order = cart.checkout()
    assert order.order_id
    assert order.timestamp
