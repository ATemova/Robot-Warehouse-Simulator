import matplotlib.pyplot as plt

maps = ["small", "medium", "dense"]

steps = [168, 212, 170]
idle = [87, 112, 233]
tasks = [6, 6, 5]

# ---- Steps ----
plt.figure()
plt.bar(maps, steps)
plt.title("Total Steps per Layout")
plt.xlabel("Map")
plt.ylabel("Steps")
plt.savefig("images/steps_comparison.png")

# ---- Idle ----
plt.figure()
plt.bar(maps, idle)
plt.title("Idle Time per Layout")
plt.xlabel("Map")
plt.ylabel("Idle Time")
plt.savefig("images/idle_time.png")

# ---- Tasks ----
plt.figure()
plt.bar(maps, tasks)
plt.title("Tasks Completed")
plt.xlabel("Map")
plt.ylabel("Tasks")
plt.savefig("images/tasks_completed.png")

plt.show()