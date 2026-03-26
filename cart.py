import json
import os
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class CartItem:
    name: str
    price: float
    quantity: int = 1

@dataclass
class Order:
    order_id: str
    customer_email: str
    items: [CartItem]
    subtotal: float
    discount: float
    tax: float
    total: float
    timestamp: str

    def email(self) -> str:
        lines = [
            f"To: {self.customer_email}",
            f"Subject: Order Confirmation #{self.order_id}",
            "",
            f"Thank you for your order!",
            "",
            "Items:",
        ]
        for item in self.items:
            lines.append(f"  {item['name']} x{item['quantity']}  ${item['price']:.2f} each")

        lines += [
            "",
            f"Subtotal:  ${self.subtotal:.2f}",
        ]
        if self.discount > 0:
            lines.append(f"Discount (loyalty 10%): -${self.discount:.2f}")
        lines += [
            f"Tax:       ${self.tax:.2f}",
            f"Total:     ${self.total:.2f}",
            "",
            f"Order placed: {self.timestamp}",
        ]
        return "\n".join(lines)

class Cart:
    def __init__(self, customer_email: str):
        self.customer_email = customer_email
        self.items: list[CartItem] = []

    def add_item(self, name: str, price: float, quantity: int = 1):
        for item in self.items:
            if item.name == name:
                item.quantity += quantity
                return
        self.items.append(CartItem(name=name, price=price, quantity=quantity))

    def remove_item(self, name: str):
        self.items = [item for item in self.items if item.name != name]

    def checkout(self, tax_rate: float = 0.08) -> dict:
        if not self.items:
            raise ValueError("Cart is empty")

        subtotal = sum(item.price * item.quantity for item in self.items)
        discount = subtotal * 0.10 if subtotal > 100 else 0.0
        discounted_subtotal = subtotal - discount
        tax = discounted_subtotal * tax_rate
        total = discounted_subtotal + tax

        order = Order(
            order_id=datetime.now().strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:6],
            customer_email=self.customer_email,
            items=[asdict(item) for item in self.items],
            subtotal=round(subtotal, 2),
            discount=round(discount, 2),
            tax=round(tax, 2),
            total=round(total, 2),
            timestamp=datetime.now().isoformat()
        )

        return order


def save_order(order: Order):
    os.makedirs("orders", exist_ok=True)
    path = os.path.join("orders", f"order_{order.order_id}.json")
    with open(path, "w") as f:
        json.dump(order.__dict__, f, indent=2)
    print(f"Order saved: {path}")


def send_confirmation_email(order: Order):
    os.makedirs("emails", exist_ok=True)
    path = os.path.join("emails", f"confirmation_{order.order_id}.txt")


    with open(path, "w") as f:
        f.write(order.email())
    print(f"Confirmation email written: {path}")
