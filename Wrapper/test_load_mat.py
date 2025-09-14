import h5py
import numpy as np
from obspy import UTCDateTime, Stream, Trace

# Load the .mat file using h5py
with h5py.File('Data/Test_Noah_2.mat', 'r') as f:
    # Extract the data
    PS_group = f['PS']
    
    # Extract posixtime from the PS group
    posixtime = PS_group['posixtime'][()]  # POSIX time values
    
    # Extract other datasets
    FS = PS_group['FS'][()]  # Sampling frequency
    t = PS_group['t'][()]  # Time vector (1x3001 double)
    
    # Extract Signal data (dereference the object)
    Signal_ref = PS_group['Signal'][()]  # This is a 2D array of references
    print("Signal_ref shape:", Signal_ref.shape)  # Debugging
    
    # Initialize an empty list to store the actual signal data
    Signal = []
    
    # Loop through each reference in Signal_ref and dereference it
    for ref in Signal_ref:
        # Dereference each row of references
        row_data = []
        for r in ref:
            row_data.append(f[r][()])  # Dereference to get the actual data
        Signal.append(row_data)
    
    # Convert the list of lists to a NumPy array
    Signal = np.array(Signal)
    
    # Reshape Signal to remove singleton dimensions
    Signal = np.squeeze(Signal)
    print("Signal shape after squeezing:", Signal.shape)  # Debugging

# List of station names (replace with your actual station names)
stations = ['STA1', 'STA2', 'STA3', 'STA4', 'STA5', 'STA6', 'STA7', 'STA8', 'STA9']

# Create an empty ObsPy Stream
stream = Stream()

# Loop through each sensor (j traces)
for j in range(Signal.shape[0]):
    # Create a new Trace object
    trace = Trace()
    
    # Assign the signal data to the trace
    trace.data = Signal[j, :]  # Use the j-th row of Signal
    
    # Set the sampling rate
    trace.stats.sampling_rate = FS[0]
    
    # Set the start time using POSIX time (convert to UTCDateTime)
    trace.stats.starttime = UTCDateTime(posixtime)
    
    # Set the channel (station name)
    trace.stats.station = stations[j]
    
    # Add the trace to the stream
    stream.append(trace)

# Now `stream` contains j traces with the correct metadata and data
print(stream)