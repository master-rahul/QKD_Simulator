# src/simulator/advance_simulation.py
import os
import csv
import copy
import time
import json
import pickle
import random
import threading
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.utils.logger import setup_logger
from datetime import datetime
from collections import deque
from src.config import settings
from src.core.network import Network
from src.core.tdm_matrix import TDMMatrix
from src.core.allocator import ProvisionRequestAllocatorFF
from src.core.slot_processor import SlotProcessor

log_simulation = setup_logger('simulation', settings.LOG_FILES["simulation"])
csv_file_path = "logs/simulation_results.csv"

def load_request_set():
    with open("data/request_set.pkl", "rb") as f:
        return pickle.load(f)

def run_simulation():
    open(settings.LOG_FILES["slot_processor"], "w").close()
    open(settings.LOG_FILES["requester"], "w").close()
    open(settings.LOG_FILES["allocator"], "w").close()
    open(settings.LOG_FILES["slot_process"], "w").close()
    open(settings.LOG_FILES["updater"], "w").close()
    open(settings.LOG_FILES["start_allocation"], "w").close()
    open(settings.LOG_FILES["simulation"], "w").close()
    open(settings.LOG_FILES["simulation_results"], "w").close()


    # Load the request list from JSON file
    request_json_path = "data/request_set.json"

    if not os.path.exists(request_json_path):
        raise FileNotFoundError(f"❌ Request set file not found at {request_json_path}. Please generate it first.")

    with open(request_json_path, "r") as f:
        request_list = json.load(f)
    # ---------------------------------------------------------------
    ksr = []
    erlang_values = list(range(20, settings.MAX_ERLANG, 20))
    
    for i in range(5):
        settings.CURRENT_ERLANG = 0
        settings.LAMBDA = 0
        seed_value = 42  # or any fixed number
        request_rng = random.Random(seed_value)

        ksr_i = []
        settings.K_PATHS = i+1
        log_simulation.info(f"---------------------------------Simulation for K_PATH={settings.K_PATHS} Started ----------------------------------")
        simulation = [True]   
        simulation_lock = threading.Lock()           

        global_slot_counter = [-1]        
        global_slot_counter_lock = threading.Lock()    
        
        cycle_count = [0]
        cycle_count_lock = threading.Lock()

        slot_ready_event = threading.Event()
        slot_done_event = threading.Event()

        provision_request_queue = deque()
        provision_request_queue_lock = threading.Lock()
        
        provision_request_blocked = []
        provision_request_blocked_lock = threading.Lock()
        
        # Used to calculate erlang
        request_times = {}  # {request_id: {'start': ..., 'end': ...}}
        request_times_lock = threading.Lock()

        update_request_queue = deque()
        update_request_queue_lock = threading.Lock()

        # Counters for statistics (shared across threads)
        total_generated_requests = [0]
        total_blocked_requests = [0]
        requests_counter_lock = threading.Lock()

        total_initial_request = [0]
        total_blocked_initial_request = [0]
        initial_request_counter_lock = threading.Lock()

        total_update_request = [0]
        total_blocked_update_request = [0]
        update_request_counter_lock = threading.Lock()

        network = Network() # Creating the Network 
        tdm_matrix = TDMMatrix(network.unique_links, global_slot_counter)   # Initializing the TDM Matrix

        # Class Based Threads
        slot_processor = SlotProcessor(simulation, simulation_lock, global_slot_counter, cycle_count, tdm_matrix, slot_ready_event, slot_done_event, request_times, request_times_lock, update_request_queue, update_request_queue_lock)
        request_allocator = ProvisionRequestAllocatorFF(simulation, simulation_lock, network, tdm_matrix, provision_request_queue, provision_request_blocked, global_slot_counter, global_slot_counter_lock, total_blocked_requests, requests_counter_lock, request_times, request_times_lock, update_request_queue, update_request_queue_lock)

        # Starting the Threads
        slot_processor.start()
        request_allocator.start()

        total_generated = 0
        total_blocked = 0
        
        try:
            index = 0
            for traffic_load in range(20, 260, 20):
               
                settings.CURRENT_ERLANG = traffic_load
                
                erlang = traffic_load

                # Calulating The Average Holding Time of Request in order to calculate Arrival Rate of Request based on ERLANG
                min_slots_required = settings.MIN_SLOTS
                max_slots_required = settings.MAX_SLOTS
                min_updates_required = settings.MIN_UPDATES
                max_updates_required = settings.MAX_UPDATES
                slot_time = settings.SLOT_DURATION

                # Estimate Average Holding Time H
                avg_slots = (min_slots_required + max_slots_required) / 2
                holding_time = avg_slots *  slot_time  # in seconds

                # Compute λ to match target Erlang
                settings.LAMBDA = int(erlang / holding_time)

                no_of_request = int(settings.LAMBDA * settings.NUM_SLOTS * settings.MAX_CYCLES * settings.SLOT_DURATION)
                with requests_counter_lock:
                    total_generated_requests[0] += no_of_request
                with provision_request_queue_lock:
                    #self.provision_request_queue.append(request)
                    #requests_slice = request_list[index : index + no_of_request]
                    for request in request_list[index : index + no_of_request]:
                        provision_request_queue.append(copy.deepcopy(request)) 
                index += no_of_request
                
                for slot in range((settings.MAX_CYCLES * settings.NUM_SLOTS)):
                    # making the slot available to process
                    slot_ready_event.set()
                    slot_done_event.wait()
                    slot_done_event.clear()

                # Getting statistics counters data after each Traffic Load
                with requests_counter_lock:
                    total_generated = total_generated_requests[0]
                    total_blocked = total_blocked_requests[0]
                
                # Resetting the Cycle Counter
                with cycle_count_lock:
                    cycle_count[0] = 0
                
                print(f"[TRAFFIC LOAD = {erlang}] [Generated = {total_generated}] [Blocked = {total_blocked}]  [Rate = {settings.LAMBDA}]")
                log_simulation.info(f"[TRAFFIC LOAD = {erlang}] [Generated = {total_generated}] [Blocked = {total_blocked}]  [Rate = {settings.LAMBDA}]")
                ksr_i.append((total_generated, total_blocked))


                with open(settings.LOG_FILES['simulation_results'], mode='a', newline='') as file:
                    writer = csv.writer(file)
                    if file.tell() == 0:
                        writer.writerow(["K_PATHS", "TRAFFIC_LOAD", "LAMBDA", "GENERATED", "BLOCKED"])
                    writer.writerow([settings.K_PATHS, erlang, f"{settings.LAMBDA}", total_generated, total_blocked])
            
        except KeyboardInterrupt:
            print("🛑 Simulation interrupted by user")
        
        with simulation_lock:
            simulation[0] = False
        slot_ready_event.set()
        
        #------------------- THREADS END ---------------#
        slot_processor.join(timeout=5.0)  # FIXED: Added timeout

        request_allocator.join(timeout=5.0)

        if slot_processor.is_alive():
            print("⚠️ SlotProcessor did not terminate gracefully")

        if request_allocator.is_alive():
            print("⚠️ RequestAllocator did not terminate gracefully")
        #----------------------------------------------#
        ksr.append(ksr_i)
        log_simulation.info(f"---------------------------------Simulation for K_PATH={settings.K_PATHS} Ended ----------------------------------")
    print("✅ All things completed successfully now plotting begins...")
    plot_ksr(ksr, erlang_values)
    plot_csv()


def plot_csv():
    #df = pd.read_csv("logs/simulation_results.csv")

    df = pd.read_csv(settings.LOG_FILES['simulation_results'])

    # Group data by K_PATHS (assuming you vary it in your simulation)
    grouped = df.groupby("K_PATHS")

    plt.figure(figsize=(10, 6))

    # Plot each K_PATHS group
    for k, group in grouped:
        traffic = group["TRAFFIC_LOAD"]
        blocking_rate = (group["BLOCKED"] / group["GENERATED"]) * 100  # In percentage
        plt.plot(traffic, blocking_rate, marker='o', label=f"K_PATHS = {k}")

    # Styling the plot
    plt.title("Blocking Probability vs Traffic Load")
    plt.xlabel("Traffic Load (Erlang)")
    plt.ylabel("Blocking Probability (%)")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()

    # Show or save the plot
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M')
    save_path = f"blocking_plot{timestamp}.png"
    #plt.savefig("blocking_plot.png")  # or plt.show()
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"📊 BP plot saved to {save_path}")



def plot_ksr(ksr_data, erlang_values=None):
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M')
    save_path = f"ksr_plot_{timestamp}.png"
    plt.figure(figsize=(15, 10), dpi=300)
    
    # Colors for better distinction
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
    
    all_ksr_values = []
    
    for i, ksr_i in enumerate(ksr_data):
        ksr_values = []
        x_axis = erlang_values if erlang_values else list(range(1, len(ksr_i) + 1))
        
        for (generated, blocked) in ksr_i:
            if generated == 0:
                ksr = 0
            else:
                ksr = 1 - (blocked / generated)
            ksr_values.append(ksr)
            all_ksr_values.append(ksr)
        
        # Plot with improved styling
        plt.plot(x_axis, ksr_values, 
                 label=f'K_PATHS = {i+1}',
                 color=colors[i % len(colors)],
                 linewidth=2.5,
                 marker='o',
                 markersize=5,
                 markerfacecolor='white',
                 markeredgewidth=2)
    
    # Y-axis scaling
    if all_ksr_values:
        min_ksr = min(all_ksr_values)
        max_ksr = max(all_ksr_values)
        padding = (max_ksr - min_ksr) * 0.05
        y_min = max(0, min_ksr - padding)
        y_max = min(1, max_ksr + padding)

        if (y_max - y_min) < 0.1:
            center = (y_max + y_min) / 2
            y_min = max(0, center - 0.05)
            y_max = min(1, center + 0.05)

        plt.ylim(y_min, y_max)
        current_ticks = plt.yticks()[0]
        plt.yticks(current_ticks, [f'{tick:.1%}' for tick in current_ticks])
    else:
        plt.ylim(0, 1.05)
    
    # Labels and title
    plt.title("Key Success Rate (KSR) vs Erlang Load", fontsize=16, fontweight='bold', pad=20)
    plt.xlabel("Erlang Load", fontsize=14, fontweight='bold')
    plt.ylabel("Key Success Rate (KSR)", fontsize=14, fontweight='bold')

    plt.grid(True, alpha=0.3, linestyle='--')
    plt.legend(fontsize=12, frameon=True, fancybox=True, shadow=True, loc='best', bbox_to_anchor=(1.02, 1))

    # Annotate range
    if all_ksr_values:
        plt.text(0.02, 0.98, 
                 f'KSR Range: {min_ksr:.1%} - {max_ksr:.1%}',
                 transform=plt.gca().transAxes,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.7),
                 fontsize=10,
                 verticalalignment='top')

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"📊 KSR plot saved to {save_path}")

    if all_ksr_values:
        print(f"📈 Y-axis range: {min_ksr:.1%} to {max_ksr:.1%}")
        print(f"📊 KSR improvement from K_PATHS=1 to K_PATHS=5: {max_ksr-min_ksr:.1%}")
    
    plt.close()