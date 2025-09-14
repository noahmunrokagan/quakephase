import pickle
import code
from Catalogue import *
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
import numpy as np

pickle_path = 'C:/Noah Project/quakephaseNoah/Wrapper/Parsed_File_244.pickle'
with open(pickle_path, 'rb') as file:
    data = pickle.load(file)


import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

def plot_thresh(trace, lower, upper, steps, total_time):
    data = trace.data
    times = np.linspace(0, total_time, num=len(data))
    distance = 50000

    # Generate logarithmically spaced thresholds
    pick_threshold = np.logspace(lower, upper, num=steps)
    num_picks = np.zeros(steps, dtype=int)  # Array to store the number of peaks

    for i in range(steps):
        # Find peaks using the current threshold
        i_peaks, _ = find_peaks(data, height=pick_threshold[i], distance=distance)
        num_picks[i] = len(i_peaks)

    # Plotting the results
    plt.figure(figsize=(10, 6))
    plt.plot(pick_threshold, num_picks, '-ok', label='Potential Events Found vs Probability Threshold')
    # plt.xscale('log')
    custom_ticks = [1.0e-60, 8.9e-42, 1.0e-40]
    custom_labels = ['1.0e-60', '8.9e-42', '1.0e-40']

    # Set the custom ticks and labels
    plt.xticks(ticks=custom_ticks, labels=custom_labels)

    plt.xlabel('Probability Threshold', fontsize='15')
    plt.ylabel('Number of Picks Found', fontsize='15')
    # plt.xscale('log')
    plt.suptitle('Multiplied Probability', fontsize='18')
    plt.title('Potential Events Found vs Probability Threshold', fontsize='16')
    plt.legend(loc='upper right')
    plt.show()


trace = data[0]['multiplied']
lower = -60
upper = -40
steps = 20
plot_thresh(trace, lower, upper, steps, 5)

# Example usage (assuming you have a 'trace' object and the data it contains):
# plot_thresh(trace, lower=-60, upper=-40, steps=20, total_time=100)








# Step 2: Start an interactive shell with the loaded data
# 'data' will be available in the shell
# variables = globals().copy()
# variables.update(locals())
# code.interact(local=variables)