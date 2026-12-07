class SmcSide:
    def __init__(s, d, sw=3, fvgMin=0.2, brkWin=5, obLook=10, life=30, swLook=30, mssWin=8, ifWin=15, minSL=0.3):
        s.d=d; s.sw=sw; s.fvgMin=fvgMin; s.brkWin=brkWin; s.obLook=obLook; s.life=life; s.swLook=swLook; s.mssWin=mssWin; s.ifWin=ifWin; s.minSL=minSL
        s.o=[]; s.h=[]; s.l=[]; s.c=[]
        s.lastSH=s.lastSL=None; s.lastSHb=s.lastSLb=-1
        s.zT=s.zB=None; s.zBar=s.kBar=-1; s.zAct=s.zHit=s.zFvg=False
        s.wArm=False; s.wBar=s.wUsed=-1; s.wExt=s.wMss=None
        s.iSt=0; s.iT=s.iB=None; s.iF=s.iV=-1
    def piv(s, arr, p, high):
        if len(arr) < 2*p+1: return None
        v=arr[p]
        for j in range(1,p+1):
            if high:
                if arr[p+j] > v or arr[p-j] >= v: return None
            else:
                if arr[p+j] < v or arr[p-j] <= v: return None
        return v
    def step(s, bar, o,h,l,c, atr, ema200, on, inCyc, anchor):
        for a,v in ((s.o,o),(s.h,h),(s.l,l),(s.c,c)):
            a.insert(0,v); del a[14:]
        n=len(s.o); d=s.d; atrOk = atr is not None and atr>0
        sh=s.piv(s.h,s.sw,True); spl=s.piv(s.l,s.sw,False)
        if sh is not None: s.lastSH=sh; s.lastSHb=bar-s.sw
        if spl is not None: s.lastSL=spl; s.lastSLb=bar-s.sw
        bF = atrOk and n>=3 and l>s.h[2] and (l-s.h[2])>=s.fvgMin*atr
        sF = atrOk and n>=3 and h<s.l[2] and (s.l[2]-h)>=s.fvgMin*atr
        fW = bF if d==1 else sF; fA = sF if d==1 else bF
        conf=(c-o)*d>0
        tR=False; sR=None
        if on and anchor and atrOk:
            s.zAct=s.zHit=s.zFvg=False; s.kBar=bar; oT=oB=None
            for i in range(1, min(s.obLook, n-1)+1):
                if oT is None and (s.c[i]-s.o[i])*d<0: oT=s.h[i]; oB=s.l[i]
            if oT is not None and (oT-oB)>=0.1*atr and (oB<c if d==1 else oT>c):
                s.zT=min(oT,c) if d==1 else oT; s.zB=oB if d==1 else max(oB,c); s.zBar=bar; s.zAct=True
        if s.kBar>=0 and bar-s.kBar<=s.brkWin and fW and not s.zHit and not s.zFvg and inCyc:
            s.zT = l if d==1 else s.l[2]; s.zB = s.h[2] if d==1 else h; s.zBar=bar; s.zAct=True; s.zFvg=True
        if s.zAct and bar>s.zBar:
            mid=(s.zT+s.zB)/2
            if (c<s.zB if d==1 else c>s.zT) or bar-s.zBar>s.life or not inCyc: s.zAct=False
            else:
                if (l<=s.zT if d==1 else h>=s.zB): s.zHit=True
                if s.zHit and conf and (c-mid)*d>0 and atrOk:
                    tR=True; sR = s.zB-0.1*atr if d==1 else s.zT+0.1*atr; s.zAct=False
        prot = s.lastSL if d==1 else s.lastSH; protB = s.lastSLb if d==1 else s.lastSHb
        mssL = s.lastSH if d==1 else s.lastSL; ext = l if d==1 else h
        if on and inCyc and prot is not None and bar-protB<=s.swLook and (s.wUsed<0 or protB!=s.wUsed) and (prot-ext)*d>0 and (c-prot)*d>0 and ema200 is not None and (c-ema200)*d>0 and mssL is not None and (mssL-c)*d>0:
            s.wArm=True; s.wBar=bar; s.wExt=ext; s.wMss=mssL; s.wUsed=protB
        tW=False; sW=None
        if s.wArm and bar>s.wBar:
            if bar-s.wBar>s.mssWin or (s.wExt-ext)*d>0 or not inCyc: s.wArm=False
            elif (c-s.wMss)*d>0 and atrOk: tW=True; sW=s.wExt-d*0.1*atr; s.wArm=False
        if on and inCyc and fA:
            s.iSt=1; s.iT = s.l[2] if d==1 else l; s.iB = h if d==1 else s.h[2]; s.iF=bar
        tI=False; sI=None
        if s.iSt==1 and bar>s.iF:
            if not inCyc or bar-s.iF>s.life: s.iSt=0
            elif (c>s.iT if d==1 else c<s.iB): s.iSt=2; s.iV=bar
        elif s.iSt==2 and bar>s.iV:
            mid=(s.iT+s.iB)/2
            if not inCyc or (c<s.iB if d==1 else c>s.iT) or bar-s.iV>s.ifWin: s.iSt=0
            elif (l<=s.iT if d==1 else h>=s.iB) and conf and (c-mid)*d>0 and atrOk:
                tI=True; sI = s.iB-0.1*atr if d==1 else s.iT+0.1*atr; s.iSt=0
        k = 1 if tW else 0 if tR else 2 if tI else -1
        sl = sW if k==1 else sR if k==0 else sI if k==2 else None
        if sl is not None and atrOk: sl = min(sl, c-s.minSL*atr) if d==1 else max(sl, c+s.minSL*atr)
        return k, sl
