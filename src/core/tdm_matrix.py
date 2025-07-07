# # src/core/tdm_matrix.py
import copy
import threading

from src.config import settings

class TDMMatrix:
    def __init__(self, unique_links, global_slot_counter):
        self.tdm_matrix = {
            link: [[None for _ in range(settings.NUM_SLOTS)] for _ in range(settings.NUM_WAVELENGTHS)]
            for link in unique_links
        }
        self.global_slot_counter = global_slot_counter
        self.lock = threading.Lock()
        self.remaining_slots = {}

    def are_slots_free(self, link, wavelength, start_slot, end_slot):
        """
        Check if a range of slots is free in the matrix.

        Args:
            link (str): The link identifier.
            wavelength (int): The wavelength index.
            start_slot (int): The starting slot index.
            end_slot (int): The ending slot index.

        Returns:
            bool: True if all slots in the range are free (None), False otherwise.
        """
        with self.lock:  # Acquire the lock for thread-safe access
            for slot in range(start_slot, end_slot + 1):
                if self.tdm_matrix[link][wavelength][slot] is not None:
                    return False
            return True

    def allocate_slots(self, allocation_data):
        """
        Modify multiple elements in the matrix at once.
        
        Args:
            modifications (list of dict): Each dict should contain:
                - 'link': The link identifier.
                - 'wavelength': The wavelength index.
                - 'slot': The slot index.
                - 'value': The value to set.
        """
        with self.lock:  # Acquire the lock for thread-safe access
            for allocation in allocation_data:
                link = allocation['link']
                wavelength = allocation['wavelength']
                start_slot = allocation['start_slot']
                end_slot = allocation['end_slot']
                value = allocation['value']

                 # Allocate the range of slots
                for slot in range(start_slot, end_slot + 1):
                    self.tdm_matrix[link][wavelength][slot] = value

    def reset_slot(self, global_slot_counter):
        request_freed = []
        request_ended = []
        with self.lock:
            for link in self.tdm_matrix:
                for wavelength in range(settings.NUM_WAVELENGTHS):
                        
                    if self.tdm_matrix[link][wavelength][global_slot_counter] != None:
                        request = self.tdm_matrix[link][wavelength][global_slot_counter]
                        if request['slt_rem'] == 0 and request not in request_ended:
                            request_ended.append(request)
                        #print(request)
                        request_freed.append({'link' : link, 'wave' : wavelength, 'req_id' : request['id']})
                        self.tdm_matrix[link][wavelength][global_slot_counter] = None
        return True, request_freed, request_ended



    def check_and_allocate_slots(self, path, wavelength, slot_range, request, current_slot):
        with self.lock:
            for link in path:
                sorted_link = tuple(sorted(link))
                for slot in slot_range:
                    if self.tdm_matrix[sorted_link][wavelength][slot] is not None:
                        return False

            # Save allocation metadata
            request['path'] = path
            request['wavelength'] = wavelength
            request['slot_range'] = slot_range
            
           
            if request['upd_cnt'] > 0:
                request['expected_slot'] = (current_slot + request['slots'] + request['upd_int']) % settings.NUM_SLOTS

            slots_remaining = len(slot_range) - 1
            for link in path:
                sorted_link = tuple(sorted(link))
                for slot in slot_range:
                    # Use a shallow copy to store separate per-slot request instance
                    per_slot_request = copy.deepcopy(request)
                    per_slot_request['slt_rem'] = slots_remaining
                    self.tdm_matrix[sorted_link][wavelength][slot] = per_slot_request
                    slots_remaining -= 1

            self.remaining_slots[request['id']] = len(slot_range)
            return True
