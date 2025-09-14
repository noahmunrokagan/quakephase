import os
import psutil
import time
from datetime import datetime
from AcousticEmissionWrapper import AcousticEmissionWrapper

def monitor_resources(log_file, interval=1):
    """Monitor and log system resource usage."""
    process = psutil.Process(os.getpid())
    with open(log_file, 'w') as f:
        f.write("Timestamp,CPU_Usage(%),Memory_Usage(MB)\n")
        while True:
            mem_info = process.memory_info()
            cpu_usage = process.cpu_percent()
            memory_usage = mem_info.rss / 1e6  # Convert bytes to MB
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"{timestamp},{cpu_usage},{memory_usage}\n")
            f.flush()  # Ensure data is written immediately
            time.sleep(interval)

if __name__ == "__main__":
    log_file = "resource_usage_log2.txt"
    
    print('starting script')
    start_time = datetime.now()
    print(f"Start time: {start_time}")
    
    # Start monitoring resources in a separate thread
    import threading
    monitor_thread = threading.Thread(target=monitor_resources, args=(log_file,), daemon=True)
    monitor_thread.start()
    
    # Main script
    
    file_path = 'X:/E2_rpmlab/LBQ-20220928_I_RTGR/Parsed/LBQ_20220928_I_RTGR_084.tpc5'
    save_location = 'C:/Noah Project/Noah\'s Reorganization/Experimental Data'  
    parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
    pointsPerBatch = 100e6

    sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']
    wrapper = AcousticEmissionWrapper(sensors=sensors, samplingRate=10e6, channel='FPZ')

    try:
        combined_stream_output = wrapper.apply_quakephase(parameters, file_path, pointsPerBatch)
        multiplied_trace = AcousticEmissionWrapper.multiply_traces(combined_stream_output)
        AcousticEmissionWrapper.get_vectors(trace = multiplied_trace, path = file_path, save_location=save_location)
    except Exception as e:
        print(f"Error occurred: {e}")

    end_time = datetime.now()
    print(f"End time: {end_time}")
    print(f"Total runtime: {end_time - start_time}")
    print('done')

    print(f"Resource usage log saved to {log_file}")
