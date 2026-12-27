import sys,pathlib,rf
root=pathlib.Path(sys.argv[1])
expected=[('buzzer2-01.iq',(3,12),(0,0)),('buzzer3-01.iq',(0,0),(3,12)),('buzzer23-01.iq',(3,12),(3,7))]
for name,a,b in expected:
 c=rf.analyze_file(root/name)
 assert c.row(2)[:2]==a and c.row(3)[:2]==b
 assert all(c.row(i)[0]==0 for i in (1,4,5,6,7,8,9))
 print(name,a,b)
print('All 3 real captures passed')
