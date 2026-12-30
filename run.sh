
clear

for file in abaddon/data/ahla*; do
  if [ -f "$file" ]; then
    python3 ahla/ahla.py $file abaddon/data/asm/ahla/$file
  fi
done

python3 aasm/asm.py abaddon/data/asm/main.aasm
cd abaddon

WAYLAND_DISPLAY="" cargo run

cd ..
