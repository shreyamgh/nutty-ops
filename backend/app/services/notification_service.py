from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification


def create_notification(
    db: Session,
    title: str,
    message: str,
    notification_type: str,
    prevent_duplicate: bool = True,
    auto_commit: bool = True,
) -> Notification:
    """
    Create a system notification.

    When prevent_duplicate is True, another unread notification with the
    same title, message and type will not be created.

    When auto_commit is False, the caller controls the database transaction.
    """

    if prevent_duplicate:
        existing_notification = (
            db.query(Notification)
            .filter(
                Notification.title == title,
                Notification.message == message,
                Notification.type == notification_type,
                Notification.is_read.is_(False),
            )
            .first()
        )

        if existing_notification:
            return existing_notification

    notification = Notification(
        title=title,
        message=message,
        type=notification_type,
        is_read=False,
    )

    db.add(notification)

    if auto_commit:
        db.commit()
        db.refresh(notification)
    else:
        db.flush()

    return notification


def create_low_stock_notification(
    db: Session,
    product_name: str,
    current_stock: int,
    reorder_level: int,
    warehouse_name: Optional[str] = None,
) -> Notification:
    location_text = (
        f" at {warehouse_name}" if warehouse_name else ""
    )

    return create_notification(
        db=db,
        title="Low Stock Alert",
        message=(
            f"{product_name}{location_text} has only "
            f"{current_stock} units remaining. "
            f"Reorder level is {reorder_level}."
        ),
        notification_type="LOW_STOCK",
    )


def create_expiry_notification(
    db: Session,
    batch_code: str,
    days_remaining: int,
    available_quantity: int,
) -> Notification:
    return create_notification(
        db=db,
        title="Batch Expiry Alert",
        message=(
            f"Batch {batch_code} expires in {days_remaining} days. "
            f"Available quantity: {available_quantity}."
        ),
        notification_type="EXPIRY",
    )


def create_payment_notification(
    db: Session,
    retailer_name: str,
    outstanding_balance: float,
) -> Notification:
    return create_notification(
        db=db,
        title="Payment Pending",
        message=(
            f"{retailer_name} has an outstanding balance of "
            f"₹{outstanding_balance:,.2f}."
        ),
        notification_type="PAYMENT",
    )


def create_large_order_notification(
    db: Session,
    order_id: str,
    total_amount: float,
    retailer_name: Optional[str] = None,
) -> Notification:
    retailer_text = (
        f" from {retailer_name}" if retailer_name else ""
    )

    return create_notification(
        db=db,
        title="Large Order Received",
        message=(
            f"Order {order_id[:8]}{retailer_text} was created "
            f"for ₹{total_amount:,.2f}."
        ),
        notification_type="ORDER",
    )


def create_production_notification(
    db: Session,
    batch_code: str,
    output_quantity: int,
    product_name: str,
) -> Notification:
    return create_notification(
        db=db,
        title="Production Batch Completed",
        message=(
            f"Batch {batch_code} produced {output_quantity} units "
            f"of {product_name}."
        ),
        notification_type="MANUFACTURING",
    )


def create_transfer_notification(
    db: Session,
    product_name: str,
    quantity: int,
    source_warehouse: str,
    destination_warehouse: str,
) -> Notification:
    return create_notification(
        db=db,
        title="Stock Transfer Completed",
        message=(
            f"{quantity} units of {product_name} were transferred "
            f"from {source_warehouse} to {destination_warehouse}."
        ),
        notification_type="TRANSFER",
        prevent_duplicate=False,
    )

def create_goods_receipt_notification(
    db: Session,
    grn_number: str,
    supplier_name: str,
    total_amount: float,
    accepted_quantity: int,
    auto_commit: bool = True,
) -> Notification:
    return create_notification(
        db=db,
        title="Goods Received",
        message=(
            f"GRN {grn_number} was received from {supplier_name}. "
            f"Accepted quantity: {accepted_quantity}. "
            f"Receipt value: ₹{total_amount:,.2f}."
        ),
        notification_type="PROCUREMENT",
        prevent_duplicate=True,
        auto_commit=auto_commit,
    )