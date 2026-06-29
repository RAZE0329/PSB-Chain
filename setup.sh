#!/bin/bash
#
# Copyright IBM Corp All Rights Reserved
#
# SPDX-License-Identifier: Apache-2.0
#

# This script sets up the cryptographic material and configtx artifacts
# for the BYFN (Build Your First Network) example.

set -e

# Detect architecture
ARCH=$(uname -m)
# Use docker.io as default Docker registry
DOCKER=${DOCKER:-docker}
DOCKER_COMPOSE=${DOCKER_COMPOSE:-docker-compose}
FABRIC_TAG=${FABRIC_TAG:-2.5}

# Check if docker and docker-compose are installed
command -v $DOCKER >/dev/null 2>&1 || { echo >&2 "Docker not found. Installing Docker is required."; exit 1; }
command -v $DOCKER_COMPOSE >/dev/null 2>&1 || { echo >&2 "Docker Compose not found. Installing Docker Compose is required."; exit 1; }

# Clean up old artifacts
echo "Cleaning up old artifacts..."
rm -rf ./crypto-config
rm -rf ./channel-artifacts
mkdir ./channel-artifacts

# Create crypto material
echo "Generating certificates and keys..."
$DOCKER run --rm -v $(pwd):/host -w /host \
  hyperledger/fabric-tools:$FABRIC_TAG \
  cryptogen generate --config=./crypto-config.yaml --output=/host/crypto-config

# Copy admin certificates so they are recognized by the older configtx.yaml policies
echo "Copying admin certs..."
cp crypto-config/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp/signcerts/Admin@org1.example.com-cert.pem crypto-config/peerOrganizations/org1.example.com/msp/admincerts/
cp crypto-config/peerOrganizations/org2.example.com/users/Admin@org2.example.com/msp/signcerts/Admin@org2.example.com-cert.pem crypto-config/peerOrganizations/org2.example.com/msp/admincerts/
cp crypto-config/ordererOrganizations/example.com/users/Admin@example.com/msp/signcerts/Admin@example.com-cert.pem crypto-config/ordererOrganizations/example.com/msp/admincerts/

# Generate orderer genesis block
echo "Generating orderer genesis block..."
$DOCKER run --rm -v $(pwd):/host -w /host \
  hyperledger/fabric-tools:$FABRIC_TAG \
  configtxgen -configPath /host -profile TwoOrgsOrdererGenesis -outputBlock /host/channel-artifacts/genesis.block -channelID system-channel

# Generate channel configuration transaction
echo "Generating channel configuration transaction 'channel.tx'..."
$DOCKER run --rm -v $(pwd):/host -w /host \
  hyperledger/fabric-tools:$FABRIC_TAG \
  configtxgen -configPath /host -profile TwoOrgsChannel -outputCreateChannelTx /host/channel-artifacts/mychannel.tx -channelID mychannel

# Generate anchor peer transactions
echo "Generating anchor peer update for Org1MSP..."
$DOCKER run --rm -v $(pwd):/host -w /host \
  hyperledger/fabric-tools:$FABRIC_TAG \
  configtxgen -configPath /host -profile TwoOrgsChannel -outputAnchorPeersUpdate /host/channel-artifacts/Org1MSPanchors.tx -channelID mychannel -asOrg Org1MSP

echo "Generating anchor peer update for Org2MSP..."
$DOCKER run --rm -v $(pwd):/host -w /host \
  hyperledger/fabric-tools:$FABRIC_TAG \
  configtxgen -configPath /host -profile TwoOrgsChannel -outputAnchorPeersUpdate /host/channel-artifacts/Org2MSPanchors.tx -channelID mychannel -asOrg Org2MSP

echo
echo "Generation complete"