import pickle
import os
from AcousticEmissionWrapper import AcousticEmissionWrapper

from datetime import datetime

# os.environ["OMP_NUM_THREADS"] = "2"

print('starting script')
start_time = datetime.now()
print(start_time)

directory_path = 'X:/E2_rpmlab/LBQ-20220928_I_RTGR/Parsed'
save_location = 'C:/Noah Project/Noah\'s Reorganization/Experimental Data/Experiment 20220928'

directory_list = os.listdir(directory_path)
parameters = 'C:/Noah Project/quakephaseNoah/Wrapper/parameters.yaml'
pointsPerBatch = 100e6

sensors = ['A1', 'A3', 'B1', 'B3', 'C1', 'C3', 'D1', 'D3', 'E1', 'E3', 'F1', 'F3', 'G1', 'G3', 'H1', 'H3']
wrapper = AcousticEmissionWrapper(sensors=sensors, samplingRate=10e6, channel='FPZ')

for file_name in directory_list:

    file_number = int(file_name.split('_')[-1].split('.')[0].lstrip('0'))


    if file_number == 1:

        path = directory_path + '/' + file_name
        print('running quakephase on file: ' + file_name)

        combined_stream_output = wrapper.apply_quakephase(parameters, path, pointsPerBatch)
        multiplied_trace = AcousticEmissionWrapper.multiply_traces(combined_stream_output)
        AcousticEmissionWrapper.get_vectors(multiplied_trace, path, save_location)


end_time = datetime.now()

print(end_time)


print('done')
