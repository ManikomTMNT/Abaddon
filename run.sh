
set -e
clear

mkdir -p abaddon/data/asm/ahla/
rm -rf abaddon/data/asm/ahla/* # clear icnase i delete an ahla

for file in abaddon/data/ahla/*; do
  if [ -f "$file" ] && [[ "$file" != *.aasm ]]; then
    echo "$file"
    python3 ahla/ahla.py "$file" # makes aasm files
  fi
done

for file in abaddon/data/ahla/*.aasm; do
  if [ -f "$file" ]; then
    mv "$file" abaddon/data/asm/ahla/
  fi
done


python3 aasm/asm.py abaddon/data/asm/main.aasm
cd abaddon

WAYLAND_DISPLAY="" cargo run

cd ..
