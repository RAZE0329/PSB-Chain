#!/bin/bash
#
# Copyright IBM Corp All Rights Reserved
#
# SPDX-License-Identifier: Apache-2.0
#

set -e

# Constants
CHANNEL_NAME=mychannel
CC_NAME=bank_cc
CC_VERSION=1.7  # Incremented version for upgrade
CC_SRC_PATH=/opt/gopath/src/github.com/chaincode/go

# Function to print status
printSuccess() {
  echo -e "\033[0;32m$1\033[0m"
}

echo "Starting dynamic chaincode policy upgrade..."

# Install new chaincode version on peer0.org1 and peer0.org2
echo "Installing chaincode version $CC_VERSION on peer0.org1.example.com..."
docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer chaincode install -n $CC_NAME -v $CC_VERSION -p $CC_SRC_PATH

echo "Installing chaincode version $CC_VERSION on peer0.org2.example.com..."
docker exec -e "CORE_PEER_LOCALMSPID=Org2MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051" cli peer chaincode install -n $CC_NAME -v $CC_VERSION -p $CC_SRC_PATH

# Upgrade chaincode with new collections_config
echo "Upgrading chaincode on channel with new collections config (including Data Purging and Granular Segregation)..."
docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer chaincode upgrade -o orderer.example.com:7050 -C $CHANNEL_NAME -n $CC_NAME -v $CC_VERSION -c '{"Args":["InitLedger"]}' -P "AND ('Org1MSP.member','Org2MSP.member')" --collections-config /opt/gopath/src/github.com/chaincode/collections_config.json

echo "Waiting for chaincode to be ready..."
sleep 3

printSuccess "Dynamic Collection Policy Upgrade Complete!"
