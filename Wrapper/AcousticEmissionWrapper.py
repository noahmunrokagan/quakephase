"""
This module provides a wrapper class for applying the machine learning (ML) phase picking module Quakephase.

Authors:
- Noah Munro-Kagan (noahmunrokagan@gmail.com)

Created: June 26, 2024
Last Modified: July 3, 2024

Dependencies:
- numpy
- h5py
- obspy.core
- seisbench
- gc
- sys
- os
- psutil
- time
- matplotlib.pyplot
- scipy.signal
- concurrent.futures
- quakephase
"""
import concurrent.futures
import pickle
import os
import numpy as np
import h5py
import time
import sys
import psutil
from obspy.core import Stream, Trace, UTCDateTime

from quakephase import quakephase

import seisbench
import gc

#plotting imports
import matplotlib.pyplot as plt

from obspy import read
from scipy.signal import find_peaks
from scipy.io import savemat

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Add the parent directory to the system path
sys.path.append(parent_dir)

# Now you can import the quakephase module
from quakephaseNoah import quakephaseLBQ, quakephaseLBQParallel

class AcousticEmissionWrapper:
    """
    A wrapper class for managing acoustic emission (AE) data and implementing Quakephase.
    
    Attributes:
    - sensors (list): The names of each AE sensor whos data will be loaded.
    - samplingRate (int): The sampling rate of the AE sensors.
    - channel (str, optional): AE sensors' channel code.
    - data_dict (dict): Loaded raw data from AE sensors.

    Authours:
    - Noah Munro-Kagan (noahmunrokagan@gmail.com)

    Example:
        sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']
        wrapper = AcousticEmissionWrapper(sensors = sensors, samplingRate = 10e6, channel = 'FPZ')

    """
    def __init__(self, sensors: list, samplingRate: int, channel: str = None):
        """
        Initialized the AcousticEmissionWrapper with a AE sensors, the sampling rate and a channel name
        
        Parameters:
        - sensors (list): The names of each AE sensor whos data will be loaded.
        - samplingRate (int): The sampling rate of the AE sensors.
        - channel (str, optional): AE sensors' channel code.
        
        Returns:
        None
        """
        self.sensors = sensors
        self.samplingRate = samplingRate
        self.channel = channel
        self.data_dict = {}
        self.global_starttime = UTCDateTime()
        self.global_endtime = UTCDateTime(0)

    def getSensors(self) -> list:
        return self.sensors

    def load_data(self, path: str, start_idx: int, end_idx: int) -> Stream:
        """
        Loads data from input file or directory into an Obspy Stream with a single Obspy Trace for each AE sensor and\
            adds them to self.data_dict, can be batched. Files can be in .txt, .tpc5 or .mat format.
        
        Parameters:
        path (str): Absolute path to the data file or directory.
        isDirectory (bool): Indication if path leads to a directory of files.
        num_batches (int, optional): Indication of how many separate Streams to split the input data into.

        Returns:
        None

        Raises:
        - ValueError: If the parameters were incorrect.
        - SyntaxError: If an unknown error occured.

        Example:
        path = /path/to/data/file.txt
        sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']
        wrapper = AcousticEmissionWrapper(sensors = sensors, samplingRate = 10e6, channel = 'FPZ')
        wrapper.load_data(path=path)

        Authours:
        - Noah Munro-Kagan (noahmunrokagan@gmail.com) 
        """
        try: 
            file_ending = path.split('.')[-1]
            if not isinstance(path, str) or not path.strip():
                raise ValueError("Input path cannot be empty")
            elif not file_ending == 'tpc5':
                raise ValueError("Input file must end in '.tpc5'")

            base_name = os.path.basename(path)


            stream = Stream()
            
            # Open .tpc5 file
            with h5py.File(path, 'r') as hdf5File:
                channelPathTemplate = '/measurements/00000001/channels/{:08d}/blocks/00000001/data'
                channelPathTime = channelPathTemplate.format(1).strip('data')
                startTime = hdf5File[channelPathTime].attrs['startTime']

                for sensorIndex in range(1, 17):
                
                    channelPath = channelPathTemplate.format(sensorIndex)
                    traceData = hdf5File[channelPath][start_idx:end_idx]
                    
                    trace = Trace(data=traceData)
                    trace.stats.station = self.sensors[sensorIndex - 1]
                    trace.stats.sampling_rate = self.samplingRate
                    trace.stats.channel = self.channel
                    trace.stats.starttime = UTCDateTime(startTime) + start_idx * trace.stats.delta


                    stream.append(trace)

                    del traceData, trace
                    # gc.collect()  # Force garbage collection

                return stream

        except ValueError as ve:
            print(f"ValueError: {ve}")
        except Exception as e:
            print(f"An unknown error occurred: {e}")
            

        

    def apply_quakephase(self, parameters: str, path: str, pointsPerBatch: int, pointsPerFile: int = 200e6, useRegularPort: bool = False, isParallel: bool = False):
        """
        Apply ML picking module Quakephase to the loaded data.

        Parameters:
        parameters (str): Path to a .yaml file containing the parameters for applying Quakephase.
        useRegularPort (bool): Indication if port 22 should be used when calling a seisbench model from 
            inside quakephase. Should be used on a cluster first time Quakephase is run.


        Returns:
        - a dictionary containing a corresponding streams and traces to the self.data_dict, where each 
          trace represents probability of an AE event vs time

        Raises:
        - ValueError: If input is incorrect.
        """
        print('applying quakephase')
        if not parameters or not parameters.strip():
            raise ValueError("parameters cannot be an empty string.")
        if not os.path.isfile(parameters):
            raise ValueError("parameters must be a file")

        if useRegularPort:
            seisbench.use_backup_repository()
        startTime = time.time()
        output_dictionary = {}

        num_batches = int(pointsPerFile / pointsPerBatch)

        for batch_num in range(0, num_batches):
            print(batch_num)
            start_idx = int(batch_num * (pointsPerBatch))  # Start index for the current batch
            end_idx = int(start_idx + pointsPerBatch)
            stream = self.load_data(path, start_idx, end_idx)

            print(start_idx)
            print(end_idx)
            print(stream)
            if isParallel:
                output_dictionary[str(batch_num)] = quakephaseLBQParallel.apply(stream, parameters)
            else:
                output_dictionary[str(batch_num)] = quakephaseLBQ.apply(stream, parameters)
                

            del stream
            gc.collect()

        
        combined_stream = self.combine_streams(output_dictionary)


        
        return combined_stream
    
    
    def combine_streams(self, streams_dict):
        """
        Combines multiple ObsPy streams from a dictionary into a single stream. This method handles gaps between consecutive streams by filling
        them with zeros to ensure continuous data. It iterates over each sensor station and concatenates the data of traces with matching
        stations, handling time gaps appropriately.

        Parameters:
        - streams_dict (dict): Dictionary of batched streams returned from applying Quakephase.

        Returns:
        - combined_stream (Stream): A single obspy stream containing data which is the probability of an AE event at a given point in time,
        """
        combined_stream = Stream()

        # Iterate through each sensor
        for station in self.sensors:
            combined_data = np.array([])
            trace_prev = None

            # Iterate through each stream in the dictionary
            for key, stream in streams_dict.items():
                # Find traces with the current station
                for trace in stream['prob'].select(station=station, channel='prob_P'):
                    # Concatenate the data
                    if trace_prev is not None:
                        # Calculate the time difference between the end of the last trace and the start of the current trace
                        time_diff = trace.stats.starttime - trace_prev.stats.endtime
                        num_zeros_to_add = time_diff * self.samplingRate

                        if num_zeros_to_add > 0:
                            # If there's a gap, fill it with zeros
                            zero_array = np.zeros(int(num_zeros_to_add))
                            combined_data = np.concatenate((combined_data, zero_array))
                    
                    # Concatenate the current trace's data
                    combined_data = np.concatenate((combined_data, trace.data))
                    trace_prev = trace
            # After processing all traces, check if the last trace ends before self.endtime
            
                    
            # Create a new trace with the combined data
            if combined_data.size > 0:

                new_trace = Trace(data=combined_data)
                # Set stats for the new trace
                stats = streams_dict['0']['prob'].select(station=station, channel='prob_P')[0].stats
                new_trace.stats.station = stats.station
                new_trace.stats.starttime = stats.starttime
                new_trace.stats.channel = stats.channel
                new_trace.stats.sampling_rate = stats.sampling_rate

                del stats


                # Add the new trace to the combined stream
                combined_stream.append(new_trace)

        return combined_stream


    def average_traces(stream):
        """
        Averages all trace's """
        if not isinstance(stream, Stream):
            raise TypeError("Input must be an ObsPy Stream object")
        
        num_traces = len(stream)
        if num_traces == 0:
            raise ValueError("Stream contains no traces")
        
        trace_length = len(stream[0].data)
        for trace in stream:
            if len(trace.data) != trace_length:
                raise ValueError("All traces in the stream must have the same length")

        stacked_data = np.zeros(trace_length)
        for trace in stream:
            stacked_data += trace.data
        print(stream[0].stats.starttime)
        averaged_data = stacked_data / num_traces
        averaged_trace = Trace(data=averaged_data)
        averaged_trace.stats = stream[0].stats.copy()
        averaged_trace.stats.station = 'avg'
        return averaged_trace

    def multiply_traces(stream):
        multiplied_trace = Trace()

        trace_length = len(stream[0].data)
        for trace in stream:
            if len(trace.data) != trace_length:
                raise ValueError("All traces in the stream must have the same length")


        multiplied_data = np.full((1,trace_length),1, dtype=float)[0,:]

        for trace in stream:
            multiplied_data *= trace.data
        print(stream[0].stats.starttime)
        multiplied_trace = Trace(data=multiplied_data)
        multiplied_trace.stats = stream[0].stats.copy()
        multiplied_trace.stats.station = 'multiplied'

        return multiplied_trace 

    def get_vectors(trace, path, save_location, threshold = 10e-60, min_peak_distance = 50e3, num_surrounding_pts = 625, fixed_offset = 500):
        data = trace.data
        start_time = trace.stats.starttime
        peaks, _ = find_peaks(data, height=threshold, distance=min_peak_distance)
        num_picks = len(peaks)

        time = [np.zeros((1, 1250)) for _ in range(num_picks)]
        SRaw = [np.zeros((16, 1250)) for _ in range(num_picks)]
        Pick_Raw = [0 for _ in range(num_picks)]

        pick_count = 0



        channelPathTemplate = '/measurements/00000001/channels/{:08d}/blocks/00000001/data'
        file_number = int(((os.path.basename(path).split('_')[-1]).split('.')[0]).replace('tpc5', ''))

        with h5py.File(path, 'r') as hdf5File:

            for peak_idx in peaks:  


                
                start_idx = max(0, peak_idx - num_surrounding_pts + fixed_offset)
                end_idx = min(len(data), peak_idx + num_surrounding_pts + fixed_offset)
        
                num_points = end_idx - start_idx


                # Resize if num_points is different from the default 1250
                if num_points != 1250:
                    SRaw[pick_count] = np.zeros((16, num_points))
                    time[pick_count] = np.zeros((1, num_points))

                for sensor_idx in range(1, 17):

                    channelPath = channelPathTemplate.format(sensor_idx)
                    try:
                        SRaw[pick_count][sensor_idx - 1] = hdf5File[channelPath][start_idx:end_idx]
                    except ValueError as e:
                        print(f"Error: {e}")
                        print(f'Pick not recorded for pick: {peak_idx} sensor index: {sensor_idx}')

                
                
                abs_start_idx = (file_number * 20) * 10e6 + start_idx
                abs_start_time = abs_start_idx / 10e6
                time[pick_count][0] = abs_start_time + np.arange(num_points) /10e6

                
                Pick_Raw[pick_count] = peak_idx + file_number * 20 * 10e6
                pick_count += 1

        struct_array = np.zeros((num_picks,), dtype=[('time', 'O'), ('SRaw', 'O'), ('Pick_Raw', 'O')])

        # Populate the structured array with data
        for i in range(num_picks):
            struct_array[i]['time'] = time[i]
            struct_array[i]['SRaw'] = SRaw[i]
            struct_array[i]['Pick_Raw'] = Pick_Raw[i]

        # Save as a .mat file with the struct array
        savemat(f'{save_location}/Processed_File_{file_number}.mat', {'SS': struct_array})


            


def plot_pwave_probabilities(stream, station_name, upper, total_time):
    # Find the correct trace based on station name
    trace = stream

    if trace is None:
        print(f"No trace found with station name '{station_name}'")
        return

    # Extract data and time
    data = trace.data[0:upper]
    times = np.linspace(0, total_time, num=len(data))

    # Find peaks
    min_peak_height = 0.1
    min_peak_distance = int(0.005 / trace.stats.delta)
    peaks, _ = find_peaks(data, height=min_peak_height, distance=min_peak_distance)

    # Plotting
    plt.figure(figsize=(10, 6))
    plt.plot(times, data, 'k-', label='P-Wave Probability')
    plt.scatter(times[peaks], data[peaks], color='red', label='Highest Peaks', zorder=3)
    
    plt.yscale('log')
    plt.xlabel('Relative Time')
    plt.ylabel('P-Wave Probability')
    plt.title(f'P-Wave Probability with Highest Peaks in Time Windows for Event {trace.stats.network}{trace.stats.station}')
    plt.legend()

    def plot_pwave_probabilities_nopicks(stream, station_name, upper):
        # Find the correct trace based on station name
        trace = stream

        if trace is None:
            print(f"No trace found with station name '{station_name}'")
            return

        # Extract data and time
        data = trace.data[0:upper]
        times = np.linspace(0, 5, num=len(data))

        # Plotting
        plt.figure(figsize=(10, 6))
        plt.plot(times, data, 'k-', label='P-Wave Probability')
        
        # plt.yscale('log')
        plt.xlabel('Relative Time (s)')
        plt.yscale('log')
        plt.ylabel('Stacked P-Wave Probability (log)')
        plt.title(f'Multiplied P-Wave Probability')
        plt.legend(loc='upper left')

        # Customize grid lines to appear only at powers of 10
    

        plt.show()

        # Customize grid lines to appear only at powers of 10
    

        plt.show()


