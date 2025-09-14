#!/bin/bash

#SBATCH --job-name=FullProfile8   # Job name
#SBATCH --output=/cluster/scratch/nmunro/Output8.log  # Output file
#SBATCH --error=/cluster/scratch/nmunro/Error8.log  # Error file
#SBATCH --time=06:00:00                   # Time limit hrs:min:sec
#SBATCH --cpus-per-task=30           # Number of CPU cores per task
#SBATCH --mem-per-cpu=4GB                # Total memory limit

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

# Run your Python script from the current directory
python3 /cluster/scratch/nmunro/quakephaseNoah/Wrapper/main.py --data_path "LBQ-20220331-I-BESND_100.tpc5"

# Deactivate the virtual environment (optional, the job ends here anyway)
deactivate

echo "Job completed."
