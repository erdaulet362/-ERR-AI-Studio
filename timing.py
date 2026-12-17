"""Map Piper phoneme durations to illustrated mouth shapes at frame centres."""
import math
def visemes(phones, samples, rate, frames, fps=24, lead=1/6):
    if not phones:return []
    if sum(n for _,n in phones)!=samples or rate<=0 or any(n<0 for _,n in phones):
        raise ValueError('alignment duration mismatch')
    poses=[[0,0]]*frames
    end=0
    for phone,n in phones:
        begin=end
        end+=n
        if phone in {'m','b','p',' ','_','^','$','.',',','!','?',':',';','ˈ','ˌ'}: pose=[0,0]
        elif phone in 'ʊoɔuøœʉy':pose=[12,18]
        elif phone in 'aɐɑæɒ':pose=[23,23]
        elif phone in 'eɛɪiɯəɨ':pose=[24,9]
        else:pose=[16,5]
        def idx(s):return max(0,min(frames,math.ceil((lead+s/rate)*fps-.5)))
        for j in range(idx(begin),idx(end)):poses[j]=pose
    return poses
