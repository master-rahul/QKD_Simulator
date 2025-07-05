# src/core/slot_processor_erlang.py

import copy
import time
import threading
from src.config import settings
from src.utils.logger import setup_logger

log_slot = setup_logger('slot_processor', settings.LOG_FILES["slot_processor"])
log_slotter = setup_logger('slot_process', settings.LOG_FILES["slot_process"])


class SlotProcessor(threading.Thread):
    def __init__(self, simulation, simulation_lock, global_slot_counter, cycle_count, tdm_matrix,
                 slot_ready_event, slot_done_event, request_times, request_times_lock, update_request_queue, update_request_queue_lock):
        super().__init__(daemon=True)
        self.simulation = simulation
        self.simulation_lock = simulation_lock
        self.global_slot_counter = global_slot_counter
        self.cycle_count = cycle_count
        self.tdm_matrix = tdm_matrix
        self.slot_ready_event = slot_ready_event
        self.slot_done_event = slot_done_event
        self.request_times = request_times 
        self.request_times_lock = request_times_lock
        self.update_request_queue = update_request_queue
        self.update_request_queue_lock = update_request_queue_lock
        self.counter_lock = threading.Lock()
        self.check = False

    def log_stats(self, request_freed, request_ended, current_slot):
        freed_ids = ", ".join(str(req['req_id']) for req in request_freed)
        ended_ids = ", ".join(str(req['id']) for req in request_ended)
        update_ids = ", ".join(str(req['id']) for req in request_ended if req['upd_cnt'] > 0)

        log_slotter.info(f"[SLOT = {current_slot}] [FREED = {freed_ids}] [ENDED = {ended_ids}] [UPDATE = {update_ids}]")
        #print(f"[SLOT = {current_slot}] [FREED = {freed_ids}] [ENDED = {ended_ids}] [UPDATE = {update_ids}]")
    
    # def process_ended_request(self, request_ended, current_slot):
    #     with self.update_request_queue_lock:
    #         for request in request_ended:
    #             if request['upd_cnt'] > 0: 
    #                 if request['is_upd']:
    #                     request['upd_cnt'] -= 1
    #                 else:
    #                     request['is_upd'] = True
    #                 #self.update_request_queue.append(request)
    #                 request['expected_slot'] = (current_slot + request['upd_int']) % settings.NUM_SLOTS
    #                 self.update_request_queue.append(copy.deepcopy(request))


    def process_ended_request(self, request_ended, current_slot):
        update_list = []
        for request in request_ended:
            if request['upd_cnt'] > 0:
                if request['is_upd']:
                    request['upd_cnt'] -= 1
                else:
                    request['is_upd'] = True
                request['expected_slot'] = (current_slot + request['upd_int']) % settings.NUM_SLOTS
                update_list.append(copy.deepcopy(request))  # 🔄 avoid shared state
        if update_list:
            with self.update_request_queue_lock:
                self.update_request_queue.extend(update_list)


    def run(self):
        print("🚀 Slot Processor started")
        log_slot.info("🚀 Slot Processor started")
        if not self.check:
            time.sleep(0.01)
            self.check = True 
            with self.counter_lock:
                self.global_slot_counter[0] = 0
        try:
            while True:
                #time.sleep(1)
                start = time.monotonic()

                with self.simulation_lock:
                    if not self.simulation[0]:
                        break

                self.slot_ready_event.wait()

                with self.simulation_lock:
                    if not self.simulation[0]:
                        break

                success = self._process_and_advance_slot()

                self.slot_ready_event.clear()
                self.slot_done_event.set()

                if not success:
                    print('Issue in Processing Slot or Updating Counter')
                    log_slot.warning('Issue in Processing Slot or Updating Counter')

                elapsed = time.monotonic() - start
                remaining_time = settings.SLOT_DURATION - elapsed
                if remaining_time > 0:
                    time.sleep(remaining_time)
                else:
                    print("SLOT took more time than [SLOT PROCESSING TIME]")
                
                

        except Exception as e:
            print(f"Critical error in SlotProcessor: {e}")
            log_slot.error(f"Critical error in SlotProcessor: {e}")

    def _process_and_advance_slot(self):

        try:
            with self.counter_lock:
                current_slot = self.global_slot_counter[0]
                success, request_freed, request_ended = self.tdm_matrix.reset_slot(current_slot)

                self.log_stats(request_freed, request_ended, current_slot)
                self.process_ended_request(request_ended, current_slot)                

                if success:
                    with self.request_times_lock:
                        for freed in request_freed:
                            if freed['req_id'] in self.request_times:
                                self.request_times[freed['req_id']]['end'] = time.time()
                                #print(self.request_times)
                
                if not success:
                    print(f"Problem in Slot Processing")
                    log_slot.warning(f"Problem in Slot Processing for slot {current_slot}")
                    return False

                # Advance counter
                old_slot = current_slot
                self.global_slot_counter[0] = (current_slot + 1) % settings.NUM_SLOTS
                new_slot = self.global_slot_counter[0]

                if settings.CURRENT_ERLANG >= settings.MAX_ERLANG:
                    print(f"✅ Reached final Erlang value: {settings.CURRENT_ERLANG}")
                    with self.simulation_lock:
                        self.simulation[0] = False
                    return True

                log_slot.info(f"✅ Slot {current_slot} processed → Counter now {self.global_slot_counter[0]}")

                # Check for cycle completion
                if old_slot == settings.NUM_SLOTS - 1 and new_slot == 0:
                    self.cycle_count[0] += 1
                    print(f"Cycle {self.cycle_count[0]} completed")
                    log_slot.info(f"Cycle {self.cycle_count[0]} completed")
                return True

        except Exception as e:
            print(f"Exception during slot processing: {e}")
            log_slot.error(f"Exception during slot processing: {e}")
            return False