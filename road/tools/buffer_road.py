"""Road Se Roof Tak scheduler. Key: env BUFFER_API_KEY_ROAD. Never commit it (public repo).
  buffer_road.py list
  buffer_road.py schedule --url U --title T --text D --at "YYYY-MM-DD HH:MM"   (Dubai time)
  buffer_road.py ensure   -> watchdog: if the latest episode in state.json was rejected by Buffer (e.g. "daily posting limit", which is transient),
                             re-create it 3 min ahead, once. Never posts if it is already scheduled/sent. Needs url/title/text in the episode."""
import argparse,datetime as dt,json,os,subprocess,sys
KEY=os.environ["BUFFER_API_KEY_ROAD"].strip()
ORG="6b2259e9ebcd2e0aa32a26c6"; CH="6b225b4fb77058c040e332e6"
def gql(q,v=None):
    r=subprocess.run(["curl","-sS","-m","180","https://api.buffer.com","-H","Authorization: Bearer "+KEY,"-H","Content-Type: application/json","-d",json.dumps({"query":q,"variables":v or {}})],capture_output=True,text=True)
    o=json.loads(r.stdout)
    if o.get("errors"): sys.exit("GraphQL errors: "+json.dumps(o["errors"])[:800])
    return o["data"]
p=argparse.ArgumentParser(); s=p.add_subparsers(dest="c",required=True); s.add_parser("list"); s.add_parser("ensure")
a=s.add_parser("schedule")
for n in ("url","title","text","at"): a.add_argument("--"+n,required=True)
a=p.parse_args()
if a.c=="list":
    d=gql("query($i:PostsInput!){posts(input:$i,first:20){edges{node{id status dueAt sentAt channelId text error{message}}}}}",{"i":{"organizationId":ORG}})
    for e in d["posts"]["edges"]:
        n=e["node"]; print(n["status"],n["dueAt"],n["sentAt"],(n["text"] or "")[:60].replace("\n"," "),(n.get("error") or {}).get("message",""))
elif a.c=="ensure":
    st=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","state.json"); S=json.load(open(st)); ep=S["episodes"][-1]
    d=gql("query($i:PostsInput!){posts(input:$i,first:20){edges{node{id status dueAt text}}}}",{"i":{"organizationId":ORG}})
    mine=[e["node"] for e in d["posts"]["edges"]]
    if any(n["status"] in("scheduled","sending","sent") and (n["text"] or "")[:40]==ep["text"][:40] for n in mine):
        sys.exit("ep%s already scheduled/sent: nothing to do"%ep["n"])
    if ep.get("retried"): sys.exit("already retried once: report to owner")
    if not any(n["status"]=="error" and (n["text"] or "")[:40]==ep["text"][:40] for n in mine): sys.exit("no rejected post found: nothing to do")
    at=(dt.datetime.now(dt.timezone(dt.timedelta(hours=4)))+dt.timedelta(minutes=3)).strftime("%Y-%m-%d %H:%M")
    ep["retried"]=at; json.dump(S,open(st,"w")); sys.argv=[sys.argv[0],"schedule","--url",ep["url"],"--title",ep["title"],"--text",ep["text"],"--at",at]
    a=p.parse_args(); print("retrying at",at)
if a.c=="schedule":
    due=dt.datetime.strptime(a.at,"%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone(dt.timedelta(hours=4))).astimezone(dt.timezone.utc)
    inp={"channelId":CH,"text":a.text,"assets":[{"video":{"url":a.url}}],
      "metadata":{"youtube":{"title":a.title[:100],"privacy":"public","categoryId":"27","madeForKids":False,"isAiGenerated":False,"notifySubscribers":True}},
      "schedulingType":"automatic","mode":"customScheduled","dueAt":due.strftime("%Y-%m-%dT%H:%M:%SZ"),"needsApproval":False}
    print(gql("mutation($input:CreatePostInput!){createPost(input:$input){... on PostActionSuccess{post{id status dueAt}} ... on MutationError{message}}}",{"input":inp}))
