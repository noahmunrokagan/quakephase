
import os
import pickle
from datetime import datetime
from AcousticEmissionWrapper import AcousticEmissionWrapper
import psutil
import time
import threading
import cProfile
import pstats
from memory_profiler import profile

# File paths and parameters
path = 'X:/E2_rpmlab/LBQ-20220331-I-BESND/Parsed/LBQ-20220331-I-BESND_084.tpc5'
parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
save_location = 'C:/Noah Project/Noah\'s Reorganization/Experimental Data/Experiment 20220928'
pointsPerBatch = 100e6
sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']

# Monitor system resources (CPU, memory, I/O) periodically
def monitor_resources(interval=1.0):
    process = psutil.Process()
    while True:
        cpu_percent = psutil.cpu_percent(interval=interval, percpu=True)
        mem_info = process.memory_info()
        io_counters = process.io_counters()

        # print(f"CPU Usage per Core: {cpu_percent}")
        # print(f"Memory Usage: {mem_info.rss / (1024 ** 2):.2f} MB")
        # print(f"Disk I/O - Read: {io_counters.read_bytes / (1024 ** 2):.2f} MB, Write: {io_counters.write_bytes / (1024 ** 2):.2f} MB")

        time.sleep(interval)

@profile
def main():
    print('Starting script')
    start_time = datetime.now()
    print("Start time:", start_time)

    # Initialize the wrapper
    wrapper = AcousticEmissionWrapper(sensors=sensors, samplingRate=10e6, channel='FPZ')
    print('Wrapper created')

    # Run data loading and processing with memory profiling
    combined_stream_output = wrapper.apply_quakephase(parameters, path, pointsPerBatch)
    multiplied_trace = AcousticEmissionWrapper.multiply_traces(combined_stream_output)
    AcousticEmissionWrapper.get_vectors(multiplied_trace, path, save_location)
    
    print('Quakephase complete')
    end_time = datetime.now()
    print("End time:", end_time)
    print("Elapsed time:", end_time - start_time)


# Execution profiling
def run_with_profiling():
    with cProfile.Profile() as profiler:
        main()

    stats = pstats.Stats(profiler)
    stats.sort_stats(pstats.SortKey.TIME)  # Sort by time spent
    stats.print_stats(10)  # Print top 10 time-consuming functions

# Start the profiling setup
def start_profiling():
    monitor_thread = threading.Thread(target=monitor_resources, args=(1,), daemon=True)
    monitor_thread.start()
    run_with_profiling()

# Uncomment to run profiling in local execution
start_profiling()
