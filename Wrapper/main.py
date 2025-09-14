import cProfile
import pstats
import psutil
import timeit
import os
from Catalogue import AcousticEmissionWrapper, multiply_traces, average_traces
import gc
import pickle
from scipy.io import savemat
from scipy.signal import find_peaks
import numpy as np
import time
import argparse
os.environ["OMP_NUM_THREADS"] = "2"


def profile_code(func):
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        result = func(*args, **kwargs)
        profiler.disable()
        stats = pstats.Stats(profiler).sort_stats('cumtime')
        stats.print_stats()
        return result
    return wrapper

def measure_time(func):
    def wrapper(*args, **kwargs):
        start_time = timeit.default_timer()
        result = func(*args, **kwargs)
        elapsed = timeit.default_timer() - start_time
        print(f"Time taken for {func.__name__}: {elapsed:.2f} seconds")
        return result
    return wrapper

def monitor_resources(func):
    def wrapper(*args, **kwargs):
        process = psutil.Process(os.getpid())
        before_cpu = process.cpu_percent(interval=None)
        before_mem = process.memory_info().rss / 1024 ** 2

        result = func(*args, **kwargs)

        after_cpu = process.cpu_percent(interval=None)
        after_mem = process.memory_info().rss / 1024 ** 2
 
        print(f"CPU usage for {func.__name__}: {after_cpu - before_cpu:.2f}%")
        print(f"Memory usage for {func.__name__}: {after_mem - before_mem:.2f} MB")
        return result
    return wrapper

@profile_code
@measure_time
@monitor_resources
def run_quakephase(parameters, path):
    # Initialize the Catalogue instance
    
    def find_max_and_index_numpy(arr):
        """
        Return max value and index of max value in a numpy array
        """
        if arr.size == 0:  # Check if the array is empty
            return None, None
        max_value = np.max(arr)
        max_index = np.argmax(arr)
        return max_value, max_index

    def get_points_surrounding_single_peak(probability_stream, sensor_list, peak_index, window_size=1000):
        single_peak_dictionary = {}
        for iSensor in sensor_list:
            iSensorData = probability_stream.select(station=iSensor)[0].data[peak_index - window_size : peak_index + window_size]

            i_max_value, i_max_value_index = find_max_and_index_numpy(iSensorData)

            # Find absolute index of the point in the raw data
            relative_index_difference = i_max_value_index - window_size
            # absolute_index = peak_index + relative_index_difference
            single_peak_dictionary[str(iSensor)] = [i_max_value, relative_index_difference]

            del iSensorData
            gc.collect()

        return single_peak_dictionary

    def get_points_surrounding_multiple_peaks(probability_stream, sensor_list, peak_list, stacked_starttime, raw_starttime, window_size=1000):
        multiple_peak_dictionary = {}

        for iPeak in peak_list:

            sample_rate = 10e6

            starttime_difference = raw_starttime - stacked_starttime
            sample_diff = int(starttime_difference * sample_rate)

            raw_index = iPeak + sample_diff

            iPeakDictionary = get_points_surrounding_single_peak(probability_stream, sensor_list, raw_index, window_size=window_size)
            multiple_peak_dictionary['z' + str(iPeak)] = iPeakDictionary
        
        return multiple_peak_dictionary

    startTime = time.time()

    parsed_file_number = ((path.split('/')[-1]).split('.')[0]).split('_')[-1]

    sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']
    wrapper = AcousticEmissionWrapper(sensors = sensors, samplingRate = 10e6, channel = 'FPZ')
    print('xoxoxo')
    # Load data
    wrapper.load_data(path=path, num_batches=10)

    # Apply quakephase
    output = wrapper.apply_quakephase(parameters=parameters)

    # Save results
    # with open('total_thing.pickle', 'wb') as file:
    #     pickle.dump(output, file)
    combined_stream = wrapper.combine_streams(output)
    del output
    gc.collect()
    multiplied_trace = multiply_traces(combined_stream)
    # # averaged_trace =  average_traces(combined_stream)
    
    # gc.collect()

    # total_out = {
    #             'multiplied': multiplied_trace,
    #             'all': combined_stream
    #             },

    # with open(f'D:/Noah Project/20220331processed/Parsed_File_{parsed_file_number}.pickle', 'wb') as file:
    #     pickle.dump(total_out, file)
    # del total_out
    # gc.collect()
    


    # Load numpy data
    multiplied_data = multiplied_trace.data
   # avg_data = averaged_trace.data

    mul_stacked_starttime = multiplied_trace.stats.starttime
    raw_starttime =  combined_stream[0].stats.starttime

    del multiplied_trace
    # del average_traces
    
    gc.collect()

    # Check loaded numpy data
    
    print(np.shape(multiplied_data), np.shape(multiplied_data))

    multiplied_peaks_list, __ = find_peaks(multiplied_data, height = 10e-60, distance = int(0.005 * wrapper.samplingRate))
    # avg_peaks_list, __ = find_peaks(avg_data, height = 0.025, distance = int(0.005 * wrapper.samplingRate))

    del __
    gc.collect()
    #Check output of find_peaks

    peaks_dict = {}
    for i in range(len(multiplied_peaks_list)):
        peaks_dict['y' + str(i + 1)] = multiplied_peaks_list[i]


    multiplied_peaks_found = get_points_surrounding_multiple_peaks(combined_stream, sensors, multiplied_peaks_list, mul_stacked_starttime, raw_starttime, window_size=1000)
    # avg_peaks_found = get_points_surrounding_multiple_peaks(combined_stream, sensors, avg_peaks_list, avg_stacked_starttime, raw_starttime, window_size=1000)


    mat_dict = {
        'multiplied': {
            'starttime': [mul_stacked_starttime], 
            'peaks': multiplied_peaks_found,
            'multiplied_peaks': peaks_dict
            },
        'global_starttime': [raw_starttime]
        }


    savemat(f'D:/Noah Project/20220331processed/Parsed_File_{parsed_file_number}.mat', mat_dict)  
    del mat_dict
    gc.collect()
    

def main():
    # parser = argparse.ArgumentParser(description="Run QuakePhase on specified data file")
    # parser.add_argument('--data_path', type=str, required=True, help='Path to the data file')
    # args = parser.parse_args()
    
    # parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
    # path = args.data_path

    directory_path = "X:/E2_rpmlab/LBQ-20220331-I-BESND/Parsed"
    directory_list = os.listdir(directory_path)

    # for file_name in reversed(directory_list):
    #     file_number = int(file_name.split('_')[-1].split('.')[0].lstrip('0'))
    #     print(file_number)

    #     remainder = (file_number) - 7 % 6
    #     if remainder != 0 and file_number < 178:

    #         parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
    #         path = directory_path + '/' + file_name
    #         print('running quakephase on file: ' + file_name)
    #         run_quakephase(parameters, path)

    path = "X:/E2_rpmlab/LBQ-20220331-I-BESND/Parsed/LBQ-20220331-I-BESND_001.tpc5"
    parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
    print('running quakephase on file: ' + path)
    run_quakephase(parameters, path)
if __name__ == "__main__":
    main()

