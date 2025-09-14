#!/bin/bash

#SBATCH --job-name=WholeExperimentBackward   # Job name
#SBATCH --output=/cluster/scratch/nmunro/full/Log/Output.log  # Output file
#SBATCH --error=/cluster/scratch/nmunro/full/Log/Error.log  # Error file
#SBATCH --time=48:00:00                   # Time limit hrs:min:sec
#SBATCH --cpus-per-task=41           # Number of CPU cores per task
#SBATCH --mem-per-cpu=3GB                # Total memory limit

# Navigate to the correct directory
cd /cluster/scratch/nmunro

# Load the required modules in the correct order
module load eth_proxy 
module load gcc/13.2.0
module load python/3.11.6

export HTTP_PROXY=http://proxy.ethz.ch:3128
export HTTPS_PROXY=http://proxy.ethz.ch:3128

# Activate the virtual environment using the absolute path
source /cluster/scratch/nmunro/myenv/bin/activate

# Set permissions on the folder before running the Python script
chmod +r /cluster/scratch/nmunro/full/Parsed

DATA_DIR="/cluster/scratch/nmunro/full/Parsed/"
DATA_FILES=$(ls $DATA_DIR | grep -E '_[0-9]+\.tpc5$' | sort -t'_' -k2,2n -r)

# Loop through each file in the directory and submit a job if it matches the 7+6i pattern excluding i=0
for DATA_FILE in $DATA_FILES; do
    ENDING_NUMBER=$(echo $DATA_FILE | grep -oP '(?<=_)\d+(?=\.tpc5)')
    if [ ! -z "$ENDING_NUMBER" ]; then
        if (( (ENDING_NUMBER - 1) % 6 == 0 )); then
            echo "Skipping file: ${DATA_FILE} (matches 7+6i pattern)"
        else
            echo "Processing file: ${DATA_FILE}"
            srun python3 /cluster/scratch/nmunro/quakephaseNoah/Wrapper/main.py --data_path "${DATA_DIR}${DATA_FILE}"
        fi
    fi
done

deactivate 

echo "Job completed."
