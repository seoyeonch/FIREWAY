set terminal pdfcairo size 20cm,12cm enhanced color font "Helvetica,12"
set grid
set datafile separator whitespace

set output sprintf("diff_multi.pdf", t)

set multiplot layout 2,4 title "Temporal Comparison of Left–Right Wall Temperatures ΔT: R107 vs R113" font ",14"

set style line 1 lc rgb "#1B9E77" lw 2.4 dt solid
set style line 2 lc rgb "#D95F02" lw 2.4 dt solid
set xtics rotate by -15 font ",10"
#set ytics nomirror
set key top left font ",9"

f1="107_330.dat"
f2="107_345.dat"
f3="107_360.dat"
f4="107_375.dat"
f5="107_390.dat"
f6="107_405.dat"
f7="107_420.dat"

g1="113_330.dat"
g2="113_345.dat"
g3="113_360.dat"
g4="113_375.dat"
g5="113_390.dat"
g6="113_405.dat"
g7="113_420.dat"

set xlabel "Case" font ",10"
set ylabel "Temperature(°C)" font ",10"
set xrange [-0.6:6.6]
set yrange [0:9]

set title "330 s"
plot f1 using 0:4:xtic(1) with lines ls 1  title "107", \
     g1 using 0:4:xtic(1) with lines ls 2  title "113"

set title "345 s"
plot f2 using 0:4:xtic(1) with lines ls 1  title "107", \
     g2 using 0:4:xtic(1) with lines ls 2  title "113"

set title "360 s"
plot f3 using 0:4:xtic(1) with lines ls 1  title "107", \
     g3 using 0:4:xtic(1) with lines ls 2  title "113"

set title "375 s"
plot f4 using 0:4:xtic(1) with lines ls 1  title "107", \
     g4 using 0:4:xtic(1) with lines ls 2  title "113"

set title "390 s"
plot f5 using 0:4:xtic(1) with lines ls 1  title "107", \
     g5 using 0:4:xtic(1) with lines ls 2  title "113"

set title "405 s"
plot f6 using 0:4:xtic(1) with lines ls 1  title "107", \
     g6 using 0:4:xtic(1) with lines ls 2  title "113"

set title "420 s"
plot f7 using 0:4:xtic(1) with lines ls 1  title "107", \
     g7 using 0:4:xtic(1) with lines ls 2  title "113"

unset multiplot
unset output
