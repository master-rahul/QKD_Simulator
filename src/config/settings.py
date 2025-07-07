# src/config/setting.py
import random
from math import ceil

NODES = list(range(14))
LINKS = [tuple(sorted(link)) for link in [
    (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7),
    (7, 8), (8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 0),
    (1, 5), (2, 6), (3, 7), (4, 8), (5, 9), (6, 10), (7, 11)
]]

# NODES = list(range(1, 30))

# # Generate all possible undirected links (without self-loops)
# all_possible_links = [tuple(sorted((u, v))) for u in NODES for v in NODES if u < v]

# # Randomly sample 160 unique links
# LINKS = random.sample(all_possible_links, 44)

MAX_CYCLES = 1
NUM_SLOTS = 200
NUM_WAVELENGTHS = 4
MIN_SLOTS = 1
MAX_SLOTS = 5
MIN_SECURITY = 1
MAX_SECURITY = 4
KEY_UPDATE_TIME = {1: 50, 2: 60, 3: 70, 4: 80, 5: 90}
MIN_UPDATES = 0
MAX_UPDATES = 3
K_PATHS = 5
SLOT_DURATION = 0.02
LOG_FILES = {
    'slot_processor': 'logs/slot_processor.log',
    'requester': 'logs/requester.log',
    'allocator': 'logs/allocator.log',
    'slot_process': 'logs/slot_process.log',
    'updater': 'logs/updater.log',
    'start_allocation': 'logs/start_allocation.log',
    'simulation': 'logs/simulation.log',
    'simulation_results' : 'logs/simulation_results.csv'
}
CURRENT_ERLANG = 20
MAX_ERLANG = 260
HOLDING_TIME = ceil((MIN_SLOTS + MAX_SLOTS) / 2) * ceil((MIN_UPDATES + MAX_UPDATES) / 2) * SLOT_DURATION
#LAMBDA = CURRENT_ERLANG / HOLDING_TIME
LAMBDA = 10
UPDATE_TIME_WINDOW = 3