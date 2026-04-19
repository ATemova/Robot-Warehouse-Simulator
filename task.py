class Task:
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    COMPLETED = "COMPLETED"

    def __init__(self, pickup, dropoff, task_id=None):
        self.id = task_id
        self.pickup = pickup
        self.dropoff = dropoff

        self.status = Task.PENDING
        self.completed = False