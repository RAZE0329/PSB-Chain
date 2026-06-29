#!/bin/bash
#
# Copyright IBM Corp All Rights Reserved
#
# SPDX-License-Identifier: Apache-2.0
#

set -e

# Constants
COMPOSE_FILE=docker-compose.yaml
CHANNEL_NAME=mychannel
CC_NAME=bank_cc
CC_VERSION=1.0
CC_SRC_PATH=/opt/gopath/src/github.com/chaincode/go
CC_CHANNEL_CONFIG=${CHANNEL_NAME}
CLI_TIMEOUT=10
CLI_DELAY=3

# Docker compose prefix
COMPOSE_PROJECT_NAME=net

# Function to print status
printSuccess() {
  echo -e "\033[0;32m$1\033[0m"
}

# Function to print error and exit
errorExit() {
  echo -e "\033[0;31mERROR: $1\033[0m"
  exit 1
}

# Create network
networkUp() {
  # generate artifacts if they don't exist
  if [ ! -d "crypto-config" ]; then
    echo "Generating crypto material and genesis block..."
    ./setup.sh
  fi

  echo "Starting containers..."
  COMPOSE_PROJECT_NAME=$COMPOSE_PROJECT_NAME docker-compose -f $COMPOSE_FILE up -d 2>&1

  # Wait for containers to be ready
  echo "Waiting for containers to be ready..."
  sleep $CLI_DELAY

  # Create channel
  echo "Creating channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer channel create -o orderer.example.com:7050 -c $CHANNEL_NAME -f /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.tx --outputBlock /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.block

  # Join peers to channel
  echo "Joining peer0.org1.example.com to the channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer channel join -b /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.block

  echo "Joining peer1.org1.example.com to the channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer1.org1.example.com:7051" cli peer channel join -b /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.block

  echo "Joining peer0.org2.example.com to the channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org2MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051" cli peer channel join -b /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.block

  echo "Joining peer1.org2.example.com to the channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org2MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp" -e "CORE_PEER_ADDRESS=peer1.org2.example.com:9051" cli peer channel join -b /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/${CHANNEL_NAME}.block

  # Set anchor peers for each org
  echo "Updating anchor peers for org1..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer channel update -o orderer.example.com:7050 -c $CHANNEL_NAME -f /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/Org1MSPanchors.tx

  echo "Updating anchor peers for org2..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org2MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051" cli peer channel update -o orderer.example.com:7050 -c $CHANNEL_NAME -f /opt/gopath/src/github.com/hyperledger/fabric/peer/channel-artifacts/Org2MSPanchors.tx

  # Install chaincode on peer0.org1 and peer0.org2
  echo "Installing chaincode on peer0.org1.example.com..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer chaincode install -n $CC_NAME -v $CC_VERSION -p $CC_SRC_PATH

  echo "Installing chaincode on peer0.org2.example.com..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org2MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org2.example.com:9051" cli peer chaincode install -n $CC_NAME -v $CC_VERSION -p $CC_SRC_PATH

  # Instantiate chaincode
  echo "Instantiating chaincode on channel..."
  docker exec -e "CORE_PEER_LOCALMSPID=Org1MSP" -e "CORE_PEER_MSPCONFIGPATH=/opt/gopath/src/github.com/hyperledger/fabric/peer/crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp" -e "CORE_PEER_ADDRESS=peer0.org1.example.com:7051" cli peer chaincode instantiate -o orderer.example.com:7050 -C $CHANNEL_NAME -n $CC_NAME -v $CC_VERSION -c '{"Args":["InitLedger"]}' -P "AND ('Org1MSP.member','Org2MSP.member')" --collections-config /opt/gopath/src/github.com/chaincode/collections_config.json

  # Wait for chaincode to be ready
  sleep $CLI_DELAY

  echo "Network is up and chaincode instantiated."
}

# Tear down running network
networkDown() {
  # stop org3 containers also if in use
  COMPOSE_PROJECT_NAME=$COMPOSE_PROJECT_NAME docker-compose -f $COMPOSE_FILE down --volumes --remove-orphans
  # Don't remove the generated artifacts -- note, the ledgers are always removed
  # if you want to start over, you can always delete the directories.
  # Uncomment the following lines if you want to remove all generated artifacts
  # echo "Removing generated crypto and config tx artifacts"
  # rm -rf crypto-config
  # rm -rf channel-artifacts/*
}

# Restart network
networkRestart() {
  networkDown
  networkUp
}

# Parse commandline args
if [ "$1" = "up" ]; then
  networkUp
elif [ "$1" = "down" ]; then
  networkDown
elif [ "$1" = "restart" ]; then
  networkRestart
else
  echo "Usage: $0 <up|down|restart>"
  exit 1
fi