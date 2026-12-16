"""Data satu tiket antrean."""


class Ticket:
    def __init__(self, customer_name, created_at, status="WAITING", id=None,
                 ticket_number=None, called_at=None, completed_at=None):
        self.id = id
        self.ticket_number = ticket_number
        self.customer_name = customer_name
        self.status = status
        self.created_at = created_at
        self.called_at = called_at
        self.completed_at = completed_at

    def get_status(self):
        return self.status

    def to_dict(self):
        # dict(...) membuat salinan, sehingga objek asli tidak ikut berubah
        return dict(vars(self))
