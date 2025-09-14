import os
import paramiko
from scp import SCPClient

def create_scp_client(host, port, user, password):
    # Create a new SSH client object
    ssh = paramiko.SSHClient()
    
    # Set SSH key parameters to auto accept unknown hosts
    ssh.load_system_host_keys()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    # Connect to the host
    ssh.connect(host, port, user, password)
    
    # Create SCP client
    scp = SCPClient(ssh.get_transport())
    return scp

def upload_to_cluster(file_path, remote_path, scp_client):
    try:
        scp_client.put(file_path, remote_path)
        print(f"Successfully uploaded {file_path}")
    except Exception as e:
        print(f"Failed to upload {file_path}: {e}")

# Define the directory containing your files
directory = "X:/E2_rpmlab/LBQ-20220331-I-BESND/Parsed"
# Define the remote path on the cluster
remote_path = "/cluster/scratch/nmunro/full/tpc5Files"
# Define the remote user, host, and password
remote_user = "nmunro"
remote_host = "euler.ethz.ch"
remote_port = 22
password = os.getenv('CLUSTER_PASSWORD')

if password is None:
    password = "" # Replace with your actual password, but this is not secure

# Create SCP client
scp_client = create_scp_client(remote_host, remote_port, remote_user, password)

# List all files in the directory
all_files = sorted(os.listdir(directory))

# Filter out files 7 + 6i where i starts at 0
excluded_indices = [7 + 6 * i for i in range((309 - 7) // 6 + 1)]  # calculate range to cover up to 309 files
files_to_upload = [file for idx, file in enumerate(all_files) if idx not in excluded_indices and idx < 309]

# Upload the remaining files
for file in files_to_upload:
    file_path = os.path.join(directory, file)
    upload_to_cluster(file_path, remote_path, scp_client)

# Close the SCP client
scp_client.close()
