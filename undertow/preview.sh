# preview.sh W H outdir : 3 stills per material
S=$3; mkdir -p $S
for m in ${4:-sand velvet honey snow moss pins foam mercury crust sequin}; do
python3 - $m $1 $2 $S <<'P'
import sys;sys.path.insert(0,'.')
import choreo as c
m,W,H,S=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
k=c.make(m,1,W,H,seed=3)
c.write(k,f'{S}/{m}.path')
P
b=$(python3 -c "import choreo;print(choreo.LOOK['$m']['ball'])")
( time ./render $m $1 $2 $S/$m.path $S/$m.ev $b ${SK:-90} | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s $1x$2 -i - $S/${m}_%d.png ) 2>&1 | grep real
done
