class CustomerLedgerEntryType:
    SALE = "SALE"
    PAYMENT = "PAYMENT"
    ADJUSTMENT = "ADJUSTMENT"


class PaymentMethod:
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    UPI = "upi"
    CHEQUE = "cheque"
    CARD = "card"
    ONLINE = "online"

    ALL = {
        CASH,
        BANK_TRANSFER,
        UPI,
        CHEQUE,
        CARD,
        ONLINE,
    }