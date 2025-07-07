# src/core/allocator.py

import time
import threading
from src.config import settings
from src.utils.logger import setup_logger

log_alloc = setup_logger("allocator", settings.LOG_FILES["allocator"])
log_update = setup_logger("updater", settings.LOG_FILES["updater"])
log_start_alloc = setup_logger("start_allocation", settings.LOG_FILES["start_allocation"])

class ProvisionRequestAllocatorFF(threading.Thread):
    def __init__(self, simulation, simulation_lock, network, tdm_matrix, provisional_request_queue, provision_request_blocked, global_slot_counter, global_slot_counter_lock, total_blocked_requests, requests_counter_lock, request_times, requests_times_lock, update_request_queue, update_request_queue_lock, total_update_delay, update_delay_lock):
        super().__init__(daemon=True)
        self.simulation = simulation
        self.simulation_lock = simulation_lock
        self.network = network
        self.tdm_matrix = tdm_matrix
        self.provisional_request_queue = provisional_request_queue
        self.provision_request_blocked = provision_request_blocked
        self.global_slot_counter = global_slot_counter
        self.global_slot_counter_lock = global_slot_counter_lock
        self.requests_times = request_times
        self.requests_times_lock = requests_times_lock
        self.queue_lock = threading.Lock()
        self.total_blocked_requests = total_blocked_requests
        self.requests_counter_lock = requests_counter_lock
        self.update_request_queue = update_request_queue
        self.update_request_queue_lock = update_request_queue_lock
        self.total_update_delay = 0
        self.update_delay_lock = update_delay_lock


    def filter_out_long_paths(self, k_paths):
        filtered_k_paths = [p for p in k_paths if len(p) <= 100]
        return filtered_k_paths
    
    # def insert_from_update_queue(self, current_slot):
    #     ready_requests = []

    #     with self.update_request_queue_lock:
    #         for request in list(self.update_request_queue):
    #             slot = request.get('expected_slot')
    #             if current_slot - settings.UPDATE_TIME_WINDOW <=  slot and slot <= current_slot + settings.UPDATE_TIME_WINDOW:
    #                 self.update_request_queue.remove(request)
    #                 request['arr_slot'] = current_slot
    #                 ready_requests.append(request)

    #     if ready_requests:
    #         with self.queue_lock:
    #             self.provisional_request_queue.extend(ready_requests)
            
    #         moved_to_provision_ids = ", ".join(str(f"[ID : {req['id']:06d}, Expected Slot : {req['expected_slot']:03d}]") for req in ready_requests)
    #         log_update.info(f"[SLOT = {current_slot}] ♻️ : Request IDs :{moved_to_provision_ids} ")

    def insert_from_update_queue(self, current_slot):
        ready_requests = []

        with self.update_request_queue_lock:
            for request in list(self.update_request_queue):
                slot = request.get('expected_slot')
                
                # Insert if the request should start being considered
                if current_slot >= (slot - settings.UPDATE_TIME_WINDOW) % settings.NUM_SLOTS \
                and current_slot <= (slot + settings.UPDATE_TIME_WINDOW) % settings.NUM_SLOTS:
                    
                    self.update_request_queue.remove(request)
                    request['arr_slot'] = current_slot
                    ready_requests.append(request)

        if ready_requests:
            with self.queue_lock:
                self.provisional_request_queue.extend(ready_requests)

            moved_to_provision_ids = ", ".join(
                str(f"[ID : {req['id']:06d}, Expected Slot : {req['expected_slot']:03d}]") 
                for req in ready_requests
            )
            log_update.info(f"[SLOT = {current_slot}] ♻️ : Request IDs :{moved_to_provision_ids}")

    def sort_update_request(self):
        pass

    def run(self):
        print("🚦 Allocator Thread Started")
        while True:
            with self.simulation_lock:
                if not self.simulation[0]:
                    break
            
            with self.global_slot_counter_lock:
                current_slot = self.global_slot_counter[0]
                self.insert_from_update_queue(current_slot)

            with self.queue_lock:
                if not self.provisional_request_queue:
                    time.sleep(0.00001)
                    continue
                request = self.provisional_request_queue.popleft()
            
            if request['is_upd']:
                log_start_alloc.info(f"UR: {request['id']:06d} 🔁 ALLOCATING | Src: {request['src']:2d} → Dst: {request['dst']:2d}")
            else:
                log_start_alloc.info(f"PR: {request['id']:06d} 🔁 ALLOCATING | Src: {request['src']:2d} → Dst: {request['dst']:2d}")

            if request['is_upd']:
                path = request['path']      
                slots_needed = request['slots']

                expected_slot = request['expected_slot']
                update_time_window = settings.UPDATE_TIME_WINDOW
                allocated = False

                for i in range(2 * update_time_window + 1):
                    start_slot = (expected_slot - update_time_window + i) % settings.NUM_SLOTS
                    slot_range = [(start_slot + j) % settings.NUM_SLOTS for j in range(slots_needed)]

                    if current_slot in slot_range:
                        continue

                    for wavelength in range(settings.NUM_WAVELENGTHS):
                        if self.tdm_matrix.check_and_allocate_slots(path, wavelength, slot_range, request, current_slot):
                            allocated = True
                            log_alloc.info(f"UR: {request['id']:06d} 🔁 ALLOCATED | Src: {request['src']:2d} → Dst: {request['dst']:2d} | Slots: {slots_needed:2d} | Wvl: {wavelength:1d} | SlotRange: {str(slot_range):<20}")
                            # Correctly compute KUD here
                            with self.update_delay_lock:
                                self.total_update_delay += abs(slot_range[0] - expected_slot)
                            break
                    if allocated:
                        break

                if not allocated:
                    log_alloc.info(f"UR: {request['id']:06d} ❌ BLOCKED   | Src: {request['src']:2d} → Dst: {request['dst']:2d} | Slots: {slots_needed:2d} | Wvl: {wavelength:1d}")
                    with self.queue_lock:
                        self.provision_request_blocked.append(request)

                    with self.requests_counter_lock:
                        self.total_blocked_requests[0] += 1

                    with self.requests_times_lock:
                        if request['id'] in self.requests_times:
                            self.requests_times[request['id']]['end'] = time.time()

            else:
                k_paths = self.network.compute_k_paths(request['src'], request['dst'], settings.K_PATHS)

                if not k_paths:
                    log_alloc.info(f"PR: {request['id']:5d} BLOCKED - No path present")
                    with self.queue_lock:
                        self.provision_request_blocked.append(request)
                    with self.requests_counter_lock:
                        self.total_blocked_requests[0] += 1
                    continue
                

                # FOR FILTERING OUT TO MUCH LONG PATHS
                k_paths = self.filter_out_long_paths(k_paths)

                allocated = False
                for path in k_paths:
                    for wavelength in range(settings.NUM_WAVELENGTHS):
                        for start_slot in range(settings.NUM_SLOTS):
                            slot_range = [(start_slot + i) % settings.NUM_SLOTS for i in range(request['slots'])]

                            # Skip if current slot is in the range
                            if current_slot in slot_range:
                                continue

                            if self.tdm_matrix.check_and_allocate_slots(path, wavelength, slot_range, request, current_slot):
                                allocated = True
                                log_alloc.info(f"PR: {request['id']:06d} ✅ ALLOCATED | Src: {request['src']:2d} → Dst: {request['dst']:2d} | Slots: {request['slots']:2d} | Wvl: {wavelength:1d} | SlotRange: {str(slot_range):>13}")
                                break
                        if allocated:
                            break
                    if allocated:
                        break

                if not allocated:
                    log_alloc.info(f"PR: {request['id']:06d} ❌ BLOCKED   | Src: {request['src']:2d} → Dst: {request['dst']:2d} | Slots: {request['slots']:2d}")
                    with self.queue_lock:
                        self.provision_request_blocked.append(request)
                    
                    with self.requests_counter_lock:
                        self.total_blocked_requests[0] += 1
                    
                    with self.requests_times_lock:
                        if request['id'] in self.requests_times:
                            self.requests_times[request['id']]['end'] = time.time()