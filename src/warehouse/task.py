"""Pickup--delivery task: a (pickup, dropoff) pair with an id and state."""

class Task:
    """A pickup -> dropoff delivery job."""

    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    COMPLETED = "COMPLETED"

    def __init__(self, pickup, dropoff, task_id=None):
        self.id = task_id
        self.pickup = pickup
        self.dropoff = dropoff
        self.status = Task.PENDING
        self.completed = False

    def __repr__(self):
        return f"Task(id={self.id}, {self.pickup}->{self.dropoff}, {self.status})"
