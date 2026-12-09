python3 project.py -i grids/collision.npy -s -o collision --gif -g 35 --bpm 120 -m -s &> /dev/null
python3 project.py -i grids/acorn.npy -s -o acorn -m -s -g 20 --gif &> /dev/null
python3 project.py -i grids/smiley.npy -s -o smiley -m -s -g 15 --gif &> /dev/null
echo "Generated acorn, smiley, and collision pieces. Try following the time-synced collision gif with the music!"
