"""Resume transport after a transient upstream 520/521/522/523/524/525/526/529 error."""
import runpy,sys,time,urllib.error
import run
original=run.complete
def recover(job,folder,live):
    for attempt in range(5):
        try:return original(job,folder,live)
        except urllib.error.HTTPError as err:
            if not live or err.code not in (520,521,522,523,524,525,526,529) or attempt==4:raise
            time.sleep(min(12,1.8**(attempt+1)))
if __name__=='__main__':
    run.complete=recover
    sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__')
