import re

with open('network.sh', 'r') as f:
    content = f.read()

# Define the additions for each peer based on their LocalMSPID
org1_addition = ' -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051"'
org2_addition = ' -e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051"'

# Function to add CORE_PEER_ADDRESS to docker exec
def fix_line(match):
    line = match.group(0)
    
    # If it's a join command for peer1, use peer1 address and remove -peerAddresses
    if "peer channel join" in line and "-peerAddresses" in line:
        if "peer1.org1.example.com" in line:
            line = line.replace('cli peer channel join', f'-e "CORE_PEER_ADDRESS=peer1.org1.example.com:7051" cli peer channel join')
            line = line.replace(' -peerAddresses peer1.org1.example.com:7051', '')
        elif "peer1.org2.example.com" in line:
            line = line.replace('cli peer channel join', f'-e "CORE_PEER_ADDRESS=peer1.org2.example.com:9051" cli peer channel join')
            line = line.replace(' -peerAddresses peer1.org2.example.com:7051', '')
            line = line.replace(' -peerAddresses peer1.org2.example.com:9051', '') # Just in case
    elif "CORE_PEER_LOCALMSPID=Org1MSP" in line and "CORE_PEER_ADDRESS" not in line:
        line = line.replace('cli peer', f'-e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer')
    elif "CORE_PEER_LOCALMSPID=Org2MSP" in line and "CORE_PEER_ADDRESS" not in line:
        # Note: the join for peer0.org2 has a -peerAddresses by mistake in network.sh
        if "-peerAddresses peer0.org2.example.com:7051" in line:
            line = line.replace(' -peerAddresses peer0.org2.example.com:7051', '')
        line = line.replace('cli peer', f'-e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051" cli peer')
        
    return line

# Replace all lines starting with docker exec
new_content = re.sub(r'^\s*docker exec.*?cli peer.*$', fix_line, content, flags=re.MULTILINE)

with open('network.sh', 'w') as f:
    f.write(new_content)
