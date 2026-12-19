/* Xuất thông số các toà trong khuôn viên (DULIEU.nhaCVA) ra JSON cho
   dung_nha_chung.py đọc. Chạy từ gốc repo:

     node tools/blender/xuat_nha.js build/nha.json

   Mỗi toà mang thêm "ma": tên nút glTF (vd. Nha_A, Nha_The_Chat, Phu_14), và
   "tam": tâm diện tích mặt bằng trên sa bàn, để web khớp mô hình vào đúng toà. */
var fs = require('fs'), path = require('path');
global.window = global; global.DULIEU = {};
(0, eval)(fs.readFileSync(path.join(__dirname, '..', '..', 'js', 'dulieu.js'), 'utf8'));   /* eval gián tiếp: chạy ở phạm vi toàn cục */
var D = global.DULIEU;

function boDau(s){
  return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd').replace(/Đ/g, 'D');
}
function tam(mb){
  var A = 0, cx = 0, cz = 0;
  for(var i = 0; i < mb.length; i++){
    var a = mb[(i + mb.length - 1) % mb.length], b = mb[i];
    var k = a[0] * b[1] - b[0] * a[1];
    A += k; cx += (a[0] + b[0]) * k; cz += (a[1] + b[1]) * k;
  }
  return [cx / (3 * A), cz / (3 * A)];
}

var ra = D.nhaCVA.map(function(b, i){
  var ma = b.ten ? 'Nha_' + boDau(b.ten).replace(/^Nha\s+/i, '').replace(/[^A-Za-z0-9]+/g, '_')
                 : 'Phu_' + i;
  return { i: i, ma: ma, ten: b.ten || '', tam: tam(b.matBang), matBang: b.matBang,
           tang: b.tang, caoTang: b.caoTang, kieuMai: b.kieuMai, caoMai: b.caoMai,
           matTien: b.matTien || {}, phongCach: b.phongCach, chiTiet: b.chiTiet || '',
           tuGD: b.tuGD };
});
fs.writeFileSync(process.argv[2] || 'nha.json', JSON.stringify(ra, null, 1));
ra.forEach(function(b){
  console.log(String(b.i).padStart(2), b.ma.padEnd(18), b.tang + ' tầng', b.kieuMai, b.chiTiet,
              'tâm', b.tam.map(function(v){ return v.toFixed(1); }).join(', '));
});
