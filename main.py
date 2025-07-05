#####################################
# Author : Rahul Verma, IIT Indore  #
#####################################
import os
import time
import random
import json
from src.config import settings
from src.simulator.simulation import run_simulation


def create_request_set(filename="data/request_set.json", num_requests=100000):
    os.makedirs("data", exist_ok=True)

    if os.path.exists(filename):
        with open(filename, "r") as f:
            request_list = json.load(f)
        print(f"📂 Loaded existing request list from {filename}")
        return request_list

    request_list = []
    for request_id in range(1, num_requests + 1):
        src, dst = random.sample(settings.NODES, 2)
        security_level = random.randint(settings.MIN_SECURITY, settings.MAX_SECURITY)

        request = {
            "id": request_id,
            "src": src,
            "dst": dst,
            "slots": random.randint(settings.MIN_SLOTS, settings.MAX_SLOTS),
            "sec_lvl": security_level,
            "upd_int": settings.KEY_UPDATE_TIME[security_level],
            "upd_cnt": random.randint(settings.MIN_UPDATES, settings.MAX_UPDATES),
            "arr_slot": 0,
            "arr_time": time.time(),
            "start": time.time(),
            "end": time.time(),
            "is_upd": False,
            "slt_rem": None,
            "path": None 
        }
        request_list.append(request)

    with open(filename, "w") as f:
        json.dump(request_list, f, indent=2)

    print(f"✅ Request list created and saved to {filename}")
    return request_list


if __name__ == "__main__":
    create_request_set()
    print(f"Simulation Start : {time.ctime(time.time())}")
    run_simulation()
    print(f"Simulation End : {time.ctime(time.time())}")
