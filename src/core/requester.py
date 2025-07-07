# src/core/requester.py

import copy
import time
import random
import threading
import logging

from src.config import settings
from src.utils.logger import setup_logger  # ✅ Import your logger setup

log_req = setup_logger('requester', settings.LOG_FILES['requester'])  # ✅ Setup requester logger


class RequesterGenerator(threading.Thread):
    def __init__(self, simulation, simulation_lock, provision_request_queue, provision_request_queue_lock, global_slot_counter, global_slot_counter_lock, total_generated_requests, requests_counter_lock, request_times, reqeust_times_lock, request_rng, request_list):
        super().__init__(daemon=True)
        self.simulation = simulation
        self.simulation_lock = simulation_lock
        self.provision_request_queue = provision_request_queue
        self.provision_request_queue_lock = provision_request_queue_lock
        self.global_slot_counter = global_slot_counter
        self.global_slot_counter_lock = global_slot_counter_lock
        self.total_generated_requests = total_generated_requests
        self.requests_counter_lock = requests_counter_lock
        self.request_times = request_times
        self.request_times_lock = reqeust_times_lock
        self.request_rng = request_rng
        self.request_id = 1
        self.request_list = request_list

    def run(self):
        log_req.info("🧬 Requester Generator started")
        index = 0
        while True:
            with self.simulation_lock:
                if not self.simulation[0]:
                    break
            try:
                while settings.LAMBDA == 0:
                    time.sleep(0.0001)
                arrival_interval = self.request_rng.expovariate(settings.LAMBDA)
                #arrival_interval = random.expovariate(settings.LAMBDA)
                #time.sleep(arrival_interval)
                next_arrival = time.perf_counter() + arrival_interval
                while time.perf_counter() < next_arrival:
                    time.sleep(0.00001)  # yield control

                with self.simulation_lock:
                    if not self.simulation[0]:
                        break

                # Print to console
                #print(f"PR: {request['id']:5d} | ArrSlot: {request['arr_slot']:3d} | Src: {request['src']:2d} | Dst: {request['dst']:2d} | Slots: {request['slots']:2d} | UpdInt: {request['upd_int']:2d} | UpdCnt: {request['upd_cnt']:2d}")
                request = self.request_list[index]
                index += 1
                with self.global_slot_counter_lock:
                    if self.global_slot_counter[0] < 0:
                        request['arr_slot'] = 0
                    else: 
                        request['arr_slot'] = self.global_slot_counter[0]
                # ✅ Log to file
                log_req.info(f"✅ Generated Request ID={request['id']:06d} | Src={request['src']:2d} → Dst={request['dst']:2d} | Security_Level={request['sec_lvl']} | Slot_Required={request['slots']:2d} | Arrival_Slot={request['arr_slot']:3d} | Update_Count={request['upd_cnt']:2d} | Update_Interval={request['upd_int']:2d}")

                with self.provision_request_queue_lock:
                    #self.provision_request_queue.append(request)
                    self.provision_request_queue.append(copy.deepcopy(request))
                    
                with self.requests_counter_lock:
                    self.total_generated_requests[0] += 1

                with self.request_times_lock:
                    if request['id'] not in self.request_times:
                        self.request_times[request['id']] = {'start': time.time(), 'end': None}

            except Exception as e:
                logging.error(f"Error generating request: {e}")
                log_req.error(f"⚠️ Exception in requester: {e}")
