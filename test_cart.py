import json
import os
import pytest
from cart import Cart, CartItem, Order, save_order, send_confirmation_email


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


def test_order_email_without_discount():
    order = Order(
        order_id="20260326120000-abc123",
        customer_email="alice@example.com",
        items=[
            {"name": "Widget", "price": 9.99, "quantity": 2},
            {"name": "Gadget", "price": 5.00, "quantity": 1},
        ],
        subtotal=24.98,
        discount=0.0,
        tax=2.00,
        total=26.98,
        timestamp="2026-03-26T12:00:00",
    )
    expected = (
        "To: alice@example.com\n"
        "Subject: Order Confirmation #20260326120000-abc123\n"
        "\n"
        "Thank you for your order!\n"
        "\n"
        "Items:\n"
        "  Widget x2  $9.99 each\n"
        "  Gadget x1  $5.00 each\n"
        "\n"
        "Subtotal:  $24.98\n"
        "Tax:       $2.00\n"
        "Total:     $26.98\n"
        "\n"
        "Order placed: 2026-03-26T12:00:00"
    )
    assert order.email() == expected


def test_order_email_with_discount():
    order = Order(
        order_id="20260326120000-abc123",
        customer_email="alice@example.com",
        items=[{"name": "Expensive Thing", "price": 200.00, "quantity": 1}],
        subtotal=200.00,
        discount=20.00,
        tax=14.40,
        total=194.40,
        timestamp="2026-03-26T12:00:00",
    )
    expected = (
        "To: alice@example.com\n"
        "Subject: Order Confirmation #20260326120000-abc123\n"
        "\n"
        "Thank you for your order!\n"
        "\n"
        "Items:\n"
        "  Expensive Thing x1  $200.00 each\n"
        "\n"
        "Subtotal:  $200.00\n"
        "Discount (loyalty 10%): -$20.00\n"
        "Tax:       $14.40\n"
        "Total:     $194.40\n"
        "\n"
        "Order placed: 2026-03-26T12:00:00"
    )
    assert order.email() == expected

def test_save_order_writes_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cart = Cart("alice@example.com")
    cart.add_item("Widget", 9.99, quantity=2)
    order = cart.checkout(tax_rate=0.10)

    save_order(order)

    order_file = tmp_path / "orders" / f"order_{order.order_id}.json"
    assert order_file.exists()
    data = json.loads(order_file.read_text())
    assert data["order_id"] == order.order_id
    assert data["customer_email"] == "alice@example.com"
    assert data["items"] == [{"name": "Widget", "price": 9.99, "quantity": 2}]
    assert data["subtotal"] == order.subtotal
    assert data["discount"] == order.discount
    assert data["tax"] == order.tax
    assert data["total"] == order.total
    assert data["timestamp"] == order.timestamp


def test_send_confirmation_email_writes_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cart = Cart("alice@example.com")
    cart.add_item("Widget", 9.99, quantity=2)
    order = cart.checkout(tax_rate=0.10)

    send_confirmation_email(order)

    email_file = tmp_path / "emails" / f"confirmation_{order.order_id}.txt"
    assert email_file.exists()
    assert email_file.read_text() == order.email()
