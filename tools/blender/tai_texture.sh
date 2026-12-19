#!/usr/bin/env bash
# Tải texture CC0 từ Poly Haven (polyhaven.com, miễn phí, không cần ghi công) vào thư mục $1.
set -euo pipefail
D=${1:-texture}; mkdir -p "$D"
PH=https://dl.polyhaven.org/file/ph-assets
for n in roof_tiles_14 white_stucco gravel_ground_01 grass_ground dirty_concrete; do
  for m in diff nor_gl rough; do curl -fsS -o "$D/${n}_${m}.jpg" "$PH/Textures/jpg/1k/$n/${n}_${m}_1k.jpg"; done
done
for m in diff nor_gl; do curl -fsS -o "$D/vo_cay_$m.jpg" "$PH/Textures/jpg/1k/bark_brown_02/bark_brown_02_${m}_1k.jpg"; done
curl -fsS -o "$D/la_diff.jpg"  "$PH/Models/jpg/1k/island_tree_02/island_tree_02_leaves_diff_1k.jpg"
curl -fsS -o "$D/la_alpha.png" "$PH/Models/png/1k/island_tree_02/island_tree_02_leaves_alpha_1k.png"
curl -fsS -o "$D/troi.hdr"     "$PH/HDRIs/hdr/1k/kloofendal_48d_partly_cloudy_puresky_1k.hdr"
echo "đã tải vào $D"
