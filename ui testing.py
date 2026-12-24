from copy import deepcopy

data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
copied = deepcopy(data)
num_popped = 0

for i, thing in enumerate(copied):
    if thing % 2 == 0:
        data.pop(i - num_popped)
        num_popped += 1

print(data)
