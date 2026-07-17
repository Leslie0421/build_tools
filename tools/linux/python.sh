#!/bin/bash

DATA_URL="${OO_BUILD_TOOLS_DATA_URL:-https://github.com/ONLYOFFICE-data/build_tools_data/raw/refs/heads/master}"
wget -O python3.tar.gz "${DATA_URL%/}/python/python3.tar.gz"
wget -O extract.sh "${DATA_URL%/}/python/extract.sh"

chmod +x ./extract.sh
./extract.sh

cd ./python3/bin
ln -s python3 python
cd ../../

rm ./extract.sh
rm ./python3.tar.gz
