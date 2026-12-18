from pathlib import Path
p=Path('source/score.py');s=p.read_text()
a=s.index('        if not cache');b=s.index('        a=a*',a)
s=s[:a]+'''        def read_pair():
            raw=cache.read_bytes()
            header=json.loads(meta.read_text())
            if not isinstance(header,dict) or header.get("sha")!=hashlib.sha256(raw).hexdigest():
                raise ValueError("unpaired voice cache")
            return samples(raw),header["phones"]
        try:
            a,phones=read_pair()
        except (FileNotFoundError,KeyError,ValueError,wave.Error,EOFError):
            import tempfile
            data,phones=performance(line,speaker,speed)
            a=samples(data)
            if not np.isfinite(a).all() or len(a)<RATE*.15 or np.max(abs(a))<.02:raise ValueError('silent speech')
            for dest,payload in [(cache,data),(meta,json.dumps(dict(sha=hashlib.sha256(data).hexdigest(),phones=phones)).encode())]:
                with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
                    f.write(payload)
                Path(f.name).replace(dest)
'''+s[b:]
s=s.replace("visemes(json.loads(meta.read_text()),","visemes(phones,")
Path('patch/score.py').write_text(s)
