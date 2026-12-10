#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TradingView看板数据下载：腾讯(A股/港股/美股个股) + nasdaq(美股ETF)"""
import json, time, subprocess, os, datetime, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tv_data")
os.makedirs(OUT, exist_ok=True)

# key, 腾讯代码, 显示代码, 名称, 分组, nasdaq代码(ETF用), 起始年
STOCKS = [
    # A股指数
    ("cnSHIDX","sh000001","000001","上证指数","A股指数",None,2005),
    ("cnSZIDX","sz399001","399001","深证成指","A股指数",None,2005),
    ("cnHS300","sh000300","000300","沪深300","A股指数",None,2005),
    ("cnCSI500","sh000905","000905","中证500","A股指数",None,2005),
    ("cnSTAR50","sh000688","000688","科创50","A股指数",None,2005),
    ("cnCHINEXT","sz399006","399006","创业板指","A股指数",None,2005),
    ("cnSSE50","sh000016","000016","上证50","A股指数",None,2005),
    # A股ETF
    ("cn300etf","sh510300","510300","沪深300ETF","A股ETF",None,0),
    ("cn500etf","sh510500","510500","中证500ETF","A股ETF",None,0),
    ("cnDIV","sh510880","510880","红利ETF","A股ETF",None,0),
    ("cnGOLD","sh518880","518880","黄金ETF","A股ETF",None,0),
    ("cnNQ","sh513100","513100","纳指ETF","A股ETF",None,0),
    ("cnSPX","sh513500","513500","标普500ETF","A股ETF",None,0),
    ("cnCYB","sz159915","159915","创业板ETF","A股ETF",None,0),
    ("cnSEC","sh512880","512880","证券ETF","A股ETF",None,0),
    ("cnWINE","sh512690","512690","酒ETF","A股ETF",None,0),
    ("cnSEMI","sh512480","512480","半导体ETF","A股ETF",None,0),
    ("cnSOLAR","sh515790","515790","光伏ETF","A股ETF",None,0),
    ("cnSTARetf","sh588000","588000","科创50ETF","A股ETF",None,0),
    ("cnCYB50","sz159949","159949","创业板50","A股ETF",None,0),
    ("cnHSINT","sh513330","513330","恒生互联网ETF","A股ETF",None,0),
    ("cnHSTCH","sh513180","513180","恒生科技ETF","A股ETF",None,0),
    ("cnDIVLW","sh512890","512890","红利低波ETF","A股ETF",None,0),
    # 港股指数
    ("hkHSI","hkHSI","HSI","恒生指数","港股指数",None,2000),
    ("hkHSTECH","hkHSTECH","HSTECH","恒生科技指数","港股指数",None,2000),
    ("hkHSCEI","hkHSCEI","HSCEI","国企指数","港股指数",None,2000),
    # 港股个股
    ("hk00700","hk00700","00700","腾讯控股","港股",None,0),
    ("hk09988","hk09988","09988","阿里巴巴-W","港股",None,0),
    ("hk03690","hk03690","03690","美团-W","港股",None,0),
    ("hk09618","hk09618","09618","京东集团-SW","港股",None,0),
    ("hk01810","hk01810","01810","小米集团-W","港股",None,0),
    ("hk09999","hk09999","09999","网易-S","港股",None,0),
    ("hk01024","hk01024","01024","快手-W","港股",None,0),
    ("hk09633","hk09633","09633","农夫山泉","港股",None,0),
    ("hk00388","hk00388","00388","香港交易所","港股",None,0),
    ("hk00005","hk00005","00005","汇丰控股","港股",None,0),
    ("hk01299","hk01299","01299","友邦保险","港股",None,0),
    ("hk00941","hk00941","00941","中国移动","港股",None,0),
    ("hk09961","hk09961","09961","携程集团-S","港股",None,0),
    ("hk02015","hk02015","02015","理想汽车-W","港股",None,0),
    ("hk09866","hk09866","09866","蔚来-SW","港股",None,0),
    ("hk09868","hk09868","09868","小鹏汽车-W","港股",None,0),
    ("hk02318","hk02318","02318","中国平安","港股",None,0),
    ("hk01398","hk01398","01398","工商银行","港股",None,0),
    ("hk00939","hk00939","00939","建设银行","港股",None,0),
    ("hk00386","hk00386","00386","中国石油股份","港股",None,0),
    # 港股ETF
    ("hk02800","hk02800","02800","盈富基金","港股ETF",None,0),
    ("hk03067","hk03067","03067","恒生科技ETF","港股ETF",None,0),
    ("hk02828","hk02828","02828","恒生ETF","港股ETF",None,0),
    ("hk02833","hk02833","02833","国企ETF","港股ETF",None,0),
    # 美股个股 (腾讯)
    ("usAAPL","usAAPL.OQ","AAPL","苹果","美股",None,2008),
    ("usMSFT","usMSFT.OQ","MSFT","微软","美股",None,2008),
    ("usNVDA","usNVDA.OQ","NVDA","英伟达","美股",None,2008),
    ("usTSLA","usTSLA.OQ","TSLA","特斯拉","美股",None,2008),
    ("usAMZN","usAMZN.OQ","AMZN","亚马逊","美股",None,2008),
    ("usGOOGL","usGOOGL.OQ","GOOGL","谷歌A","美股",None,2008),
    ("usMETA","usMETA.OQ","META","Meta","美股",None,2012),
    ("usBRK_B","usBRK.B.N","BRK.B","伯克希尔B","美股",None,2008),
    ("usTSM","usTSM.N","TSM","台积电","美股",None,2008),
    ("usAMD","usAMD.OQ","AMD","AMD","美股",None,2008),
    ("usNFLX","usNFLX.OQ","NFLX","奈飞","美股",None,2008),
    ("usAVGO","usAVGO.OQ","AVGO","博通","美股",None,2008),
    ("usCOIN","usCOIN.OQ","COIN","Coinbase","美股",None,0),
    ("usMSTR","usMSTR.OQ","MSTR","Strategy","美股",None,2008),
    ("usJPM","usJPM.N","JPM","摩根大通","美股",None,2008),
    ("usV","usV.N","V","Visa","美股",None,2008),
    ("usXOM","usXOM.N","XOM","埃克森美孚","美股",None,2008),
    ("usLLY","usLLY.N","LLY","礼来","美股",None,2008),
    # 美股ETF (nasdaq)
    ("usSPY","usSPY","SPY","标普500 ETF","美股ETF","SPY",2000),
    ("usQQQ","usQQQ","QQQ","纳指100 ETF","美股ETF","QQQ",2000),
    ("usVOO","usVOO","VOO","先锋标普500","美股ETF","VOO",2010),
    ("usVT","usVT","VT","全球全市场","美股ETF","VT",2008),
    ("usIWM","usIWM","IWM","罗素2000","美股ETF","IWM",2000),
    ("usDIA","usDIA","DIA","道琼斯","美股ETF","DIA",2000),
    ("usGLD","usGLD","GLD","黄金","美股ETF","GLD",2004),
    ("usSLV","usSLV","SLV","白银","美股ETF","SLV",2006),
    ("usTLT","usTLT","TLT","20年+美债","美股ETF","TLT",2002),
    ("usIEF","usIEF","IEF","7-10年美债","美股ETF","IEF",2002),
    ("usHYG","usHYG","HYG","高收益债","美股ETF","HYG",2007),
    ("usEEM","usEEM","EEM","新兴市场","美股ETF","EEM",2003),
    ("usEWJ","usEWJ","EWJ","日本","美股ETF","EWJ",1996),
    ("usEWG","usEWG","EWG","德国","美股ETF","EWG",1996),
    ("usEWU","usEWU","EWU","英国","美股ETF","EWU",1996),
    ("usEWY","usEWY","EWY","韩国","美股ETF","EWY",2000),
    ("usINDA","usINDA","INDA","印度","美股ETF","INDA",2012),
    ("usEWZ","usEWZ","EWZ","巴西","美股ETF","EWZ",2000),
    ("usEWA","usEWA","EWA","澳大利亚","美股ETF","EWA",1996),
    ("usEWC","usEWC","EWC","加拿大","美股ETF","EWC",1996),
    ("usFXI","usFXI","FXI","中国大盘","美股ETF","FXI",2004),
    ("usMCHI","usMCHI","MCHI","中国全市场","美股ETF","MCHI",2011),
    ("usXLK","usXLK","XLK","科技行业","美股ETF","XLK",1999),
    ("usXLE","usXLE","XLE","能源行业","美股ETF","XLE",1999),
    ("usXLF","usXLF","XLF","金融行业","美股ETF","XLF",1999),
    ("usXLV","usXLV","XLV","医疗行业","美股ETF","XLV",1999),
    ("usXLI","usXLI","XLI","工业行业","美股ETF","XLI",1999),
    ("usXLY","usXLY","XLY","可选消费","美股ETF","XLY",1999),
    ("usSMH","usSMH","SMH","半导体","美股ETF","SMH",2000),
    ("usAGG","usAGG","AGG","全债市","美股ETF","AGG",2003),
    ("usVNQ","usVNQ","VNQ","美国房产","美股ETF","VNQ",2004),
]

def tx_fetch(code, end_date, count=800, fq="qfq"):
    """腾讯fqkline单页"""
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,{end_date},{count},{fq}"
    for attempt in range(3):
        try:
            r = subprocess.run(["curl","-s","-m","15",url], capture_output=True, text=True, timeout=20)
            d = json.loads(r.stdout)
            k = (d.get("data") or {}).get(code)
            if not k: return None
            arr = k.get("qfqday") or k.get("day")
            if arr is None: return None
            return arr
        except Exception:
            time.sleep(1.0)
    return None

def tx_download(key, code, start_year, fq="qfq"):
    """腾讯end向前翻页拼接"""
    rows = {}  # date -> [o,c,h,l,v]
    end = ""
    for page in range(20):
        arr = tx_fetch(code, end, fq=fq)
        if not arr: break
        newn = 0
        earliest = None
        for row in arr:
            dt = row[0]
            if dt not in rows:
                rows[dt] = [float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5])]
                newn += 1
            if earliest is None or dt < earliest: earliest = dt
        if newn == 0: break
        if start_year and earliest[:4] <= str(start_year): break
        # end参数：最早日期的前一天
        y,m,d = map(int, earliest.split("-"))
        prev = datetime.date(y,m,d) - datetime.timedelta(days=1)
        end = prev.isoformat()
        time.sleep(0.25)
    return rows

def nd_fetch(sym, cls, fromd, tod):
    """nasdaq单窗"""
    url = f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass={cls}&fromdate={fromd}&todate={tod}&limit=9999"
    for attempt in range(3):
        try:
            r = subprocess.run(["curl","-s","-m","20","-H","User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36","-H","Accept: application/json","-H","Referer: https://www.nasdaq.com/",url], capture_output=True, text=True, timeout=25)
            d = json.loads(r.stdout)
            dd = (d.get("data") or {})
            tbl = (dd.get("tradesTable") or {})
            return tbl.get("rows") or []
        except Exception:
            time.sleep(1.2)
    return []

def nd_download(key, sym, start_year):
    """nasdaq分段拼接"""
    rows = {}
    today = datetime.date.today()
    # 5年一窗向前推
    seg_end = today
    guard = 0
    while guard < 12:
        guard += 1
        seg_start = seg_end - datetime.timedelta(days=365*5)
        if seg_start.year < start_year:
            seg_start = datetime.date(start_year,1,1)
        cls = "etf"
        rws = nd_fetch(sym, cls, seg_start.isoformat(), seg_end.isoformat())
        if rws is None: rws = []
        n = 0
        for r in rws:
            try:
                m,dd_,y = r["date"].split("/")
                dt = f"{y}-{m}-{dd_}"
                o = float(r["open"].replace("$","").replace(",",""))
                c = float(r["close"].replace("$","").replace(",",""))
                h = float(r["high"].replace("$","").replace(",",""))
                l = float(r["low"].replace("$","").replace(",",""))
                v = float(r["volume"].replace(",",""))
                if dt not in rows:
                    rows[dt] = [o,c,h,l,v]; n += 1
            except Exception:
                pass
        if seg_start.year <= start_year or n == 0:
            break
        seg_end = seg_start - datetime.timedelta(days=1)
        time.sleep(0.5)
    return rows

def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    ok, fail = [], []
    for (key, code, disp, name, group, ndsym, sy) in STOCKS:
        if only and only not in key: continue
        fp = os.path.join(OUT, key + ".json")
        if os.path.exists(fp):
            ok.append(key); continue
        if ndsym:
            rows = nd_download(key, ndsym, sy if sy else 2005)
        else:
            fq = "" if "指数" in group else "qfq"
            rows = tx_download(key, code, sy, fq=fq)
        if len(rows) < 50:
            fail.append((key, len(rows))); continue
        dates = sorted(rows.keys())
        obj = {"name":name,"disp":disp,"group":group,
               "t":dates,"o":[rows[d][0] for d in dates],"c":[rows[d][1] for d in dates],
               "h":[rows[d][2] for d in dates],"l":[rows[d][3] for d in dates],"v":[rows[d][4] for d in dates]}
        with open(fp,"w") as f: json.dump(obj,f,ensure_ascii=False)
        ok.append(key)
        print(f"[OK] {key} {name} {len(dates)}条 {dates[0]}~{dates[-1]}", flush=True)
        time.sleep(0.15 if not ndsym else 0.3)
    print(f"\n完成 {len(ok)} 失败 {len(fail)}")
    for k,n in fail: print(f"  [FAIL] {k} 仅{n}条")

if __name__ == "__main__":
    main()
