

import obspy
from obspy import UTCDateTime
import numpy as np
import math



def sbresample(stream, sampling_rate):
    for i, trace in enumerate(stream):
        initial_points = len(trace.data)
        # print(f"Resampling Trace {i}: Initial points = {initial_points}, Initial sampling rate = {trace.stats.sampling_rate}")

        if trace.stats.sampling_rate == sampling_rate:
            continue

        if trace.stats.sampling_rate % sampling_rate == 0:
            trace.filter("lowpass", freq=sampling_rate * 0.5, zerophase=True)
            trace.decimate(int(trace.stats.sampling_rate / sampling_rate), no_filter=True)
        else:
            trace.resample(sampling_rate, no_filter=True)

        final_points = len(trace.data)
        # print(f"Resampling Trace {i}: Final points = {final_points}, Final sampling rate = {trace.stats.sampling_rate}")
    return




def stfilter(stream, fband):
    for i, trace in enumerate(stream):
        initial_points = len(trace.data)
        stream.detrend('demean')
        stream.detrend('simple')
        if (fband[0] is None) and (isinstance(fband[1], (int, float))):
            stream.filter('lowpass', freq=fband[1], corners=2, zerophase=True)
        elif (fband[1] is None) and (isinstance(fband[0], (int, float))):
            stream.filter('highpass', freq=fband[0], corners=2, zerophase=True)
        elif (isinstance(fband[0], (int, float))) and (isinstance(fband[1], (int, float))):
            stream.filter('bandpass', freqmin=fband[0], freqmax=fband[1], corners=2, zerophase=True)
        else:
            raise ValueError(f"Invalid input for fband: {fband}!")
        final_points = len(trace.data)
        #print(f"Filtering Trace {i}: Initial points = {initial_points}, Final points = {final_points}")
    return



def check_compile_stream(istream):
    initial_points = sum(len(tr.data) for tr in istream)
    # print(f"Initial number of points in the stream: {initial_points}")

    # Merge data with the same channel
    istream.merge(method=1, fill_value=0)
    
    final_points = sum(len(tr.data) for tr in istream)
    # print(f"Number of points after merging: {final_points}")

    # Check input components and rename if necessary
    comps = [itr.stats.channel[-1].upper() for itr in istream]  # available components in the input data
    accept_comps = ['Z', 'N', 'E', '1', '2', '3']
    while not set(comps).issubset(set(accept_comps)):
        for kk in range(istream.count()):
            if istream[kk].stats.channel[-1].upper() not in accept_comps:
                if 'Z' not in comps:
                    istream[kk].stats.channel = istream[kk].stats.channel[:-1] + 'Z'
                    comps = [itr.stats.channel[-1].upper() for itr in istream]  # renew comps
                elif ('1' in comps) or ('2' in comps) or ('3' in comps):
                    for icp in ['1', '2', '3']:
                        if icp not in comps:
                            istream[kk].stats.channel = istream[kk].stats.channel[:-1] + icp
                            comps = [itr.stats.channel[-1].upper() for itr in istream]  # renew comps
                            break
                else:
                    for icp in ['N', 'E']:
                        if icp not in comps:
                            istream[kk].stats.channel = istream[kk].stats.channel[:-1] + icp
                            comps = [itr.stats.channel[-1].upper() for itr in istream]  # renew comps
                            break

    # # require 3-components inputs
    # while (istream.count()<3):
    #     # append a new trace to make 3-components
    #     if ('Z' not in comps):
    #         itrace = istream[0].copy()
    #         itrace.stats.channel = istream[0].stats.channel[:-1]+'Z'  # append a 'Z' trace
    #         itrace.data[:] = 0
    #         istream.append(itrace.copy())
    #         comps = [itr.stats.channel[-1].upper() for itr in istream]  # renew comps
    #     elif ('1' in comps) or ('2' in comps) or ('3' in comps):
    #         for icp in ['1', '2', '3']:
    #             if icp not in comps:
    #                 itrace = istream[0].copy()
    #                 itrace.stats.channel = istream[0].stats.channel[:-1]+icp
    #                 itrace.data[:] = 0
    #                 istream.append(itrace.copy())
    #                 comps = [itr.stats.channel[-1].upper() for itr in istream]  # renew comps
    #                 break
    #     else:
    #         for icp in ['N', 'E']:
    #             if icp not in comps:
    #                 itrace = istream[0].copy()
    #                 itrace.stats.channel = istream[0].stats.channel[:-1]+icp
    #                 itrace.data[:] = 0
    #                 istream.append(itrace.copy())
    #                 comps = [itr.stats.channel[-1].upper() for itr in istream]
    #                 break
    # assert(istream.count()==3)

    return istream


def array2stream(data, paras):
    # convert numpy arrays to obspy stream
    # data should be a 2D array, with shape (Nsamples, Ntraces)
    # Ntraces = Ncomponents * Nstations
    # paras is a dict, with keys: component_input
    # paras['component_input']: the input component codes, e.g., 'Z12' or 'ZNE' or 'Z'

    # set default required paramters, these does not affect model performance
    starttime = UTCDateTime(0)  # fixed, do not change!
    sampling_rate = 100  # Hz, keep the same as the default value for SeisBench ML models
    network_code = 'XX'
    station_code_prefix = 'X'
    location_code = '00'
    instrument_code = 'HH'

    component_codes = paras['component_input']
    nc = len(component_codes)  # number of input components

    stream = obspy.Stream()
    if data.ndim == 1:
        data = data.reshape((-1, 1))
    elif data.ndim == 2:
        pass
    elif data.ndim == 3:
        data = data.reshape((data.shape[0], -1))
    else:
        raise ValueError(f"Invalid input data shape: {data.shape}! Must be 1D, 2D or 3D.")
    (Nsamples, Ntraces) = data.shape
    if Ntraces%nc != 0:
        raise ValueError(f"Invalid input data shape: {data.shape}! Must be mutiples of input components: {nc}.")
    else:
        Nstations = Ntraces//nc
        # print(f"Total number of input components: {nc}, [{component_codes}].")
        # print(f"Total number of input traces: {Ntraces}.")
        # print(f"Total number of input samples: {Nsamples}.")
        # print(f"Total number of input stations: {Nstations}.")

    for ii in range(Ntraces):
        istation = ii//nc  # the station index
        icomp = ii%nc  # the component index
        station_code = f"{station_code_prefix}{istation}"
        channel_code = f"{instrument_code}{component_codes[icomp]}"
        # print(f"Format input data for station: {station_code}, channel: {channel_code}.")
        itrace = obspy.Trace(data=data[:, ii],
                             header={'starttime': starttime,
                                     'sampling_rate': sampling_rate,
                                     'network': network_code,
                                     'station': station_code,
                                     'location': location_code,
                                     'channel': channel_code,
                                     })
        stream.append(itrace)

    return stream


def expend_trace(trace, window_in_second, method):
    initial_points = len(trace.data)
    Nsamp = math.ceil(trace.stats.sampling_rate * window_in_second)
    Ninputs = trace.stats.npts
    assert(Nsamp > Ninputs)
    trace_starttime = trace.stats.starttime
    npad_half = math.ceil((Nsamp - Ninputs) * 0.5)
    trace.data = np.pad(array=trace.data, pad_width=(npad_half, npad_half), mode=method)
    trace.stats.starttime = trace_starttime - npad_half * trace.stats.delta
    final_points = len(trace.data)
    # print(f"Expend Trace: Initial points = {initial_points}, Final points = {final_points}")
    return trace




