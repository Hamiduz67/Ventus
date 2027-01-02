# Road Se Roof Tak analytics (YouTube Studio)
| read on | video | age | views | stayed/swiped | avg view | subs |
|---|---|---|---|---|---|---|
| 2026-12-17 08:53 | ep001 Road ki layers (44 s) | ~12 h | 107 (61 engaged) | 57.6% / 42.4% | 0:17 | 0 |

Changes: ep002 cuts length 44 s -> 22.5 s (the only change being tested; compare stayed % and average % viewed).
| 2026-12-18 08:18 | ep001 Road ki layers (44 s) | ~36 h | 1,207 (785 engaged) | 66.5% / 33.5% | 0:20 (~45%) | 0 |
| 2026-12-18 08:20 | ep002 Building foundation (23 s) | ~8 h (sent 00:07) | 34 | too early | - | - |

Notes: ep001 viewers: 97% Shorts feed, India 71%, Bangladesh 16%, Pakistan 4%. 1.2k views but 0 subscribers, so the problem is conversion, not reach.
ep003 (Fri) changes only the ending: spoken CTA becomes "roz ek naya topic, follow karein" (was a generic follow ask).
Buffer: ep002 post at 19:52 on 12-17 was rejected ("daily posting limit"), retry at 00:06 worked. buffer_road.py ensure + watchdog added.
| 2026-12-19 08:51 | ep001 Road ki layers (44 s) | ~3 d | 1.2k | 66.6% / 33.4% | ~0:14 (4.7 h watch) | 0 |
| 2026-12-19 08:51 | ep002 Building foundation (23 s) | ~1.3 d | 36 | 27.5% / 72.5% | - (0.1 h) | 0 |
| 2026-12-19 08:51 | ep003 Sariya (26 s) | ~14 h | 708 | 50.1% / 49.9% | ~0:09 (1.7 h watch) | 0 |

Read 12-19: the 44 s reel still holds viewers best (66.6% stayed vs 50.1% and 27.5% for the 23-26 s ones), so the short fact-card format lost. Today (ep004) is the first long story-chain reel (60-75 s, runbook format of 12-18); the one change tested is length/format. Subs still 0 on all three: conversion remains the open problem (follow ask only in last 3 s).
| 2026-12-20 16:12 | ep004 Curing (57 s, v2, voice only, via Buffer) | ~21 h | 0 | no data (0 impressions) | - | 0 |
| 2026-12-20 16:12 | ep001 / ep002 / ep003 | 4 d / 2.6 d / 2.9 d | 1,216 / 49 / 1,091 | - | - | 0 |

Read 12-20: ep004 is Public, plays, no notices, Not made for Kids, Buffer shows sent on time 19:19 12-19, but YouTube gave it zero views and no reach data in 21 h (ep001-003 all got views in the first hours). Not a quality/retention problem: it was never shown. SD flag is not the cause (ep003 is SD too and got 1,091). Cause unknown; do not re-upload blindly. Next reel (Mon) is the test: if it also gets ~0, the problem is channel-level.
| 2026-12-21 08:15 | ep004 Curing (57 s story) | ~1.5 d | 6 (4 search, 2 Shorts feed) | 100% / 0% (no data) | - | 0 |
| 2026-12-21 08:15 | ep005 Slump (61 s story) | ~12 h | 1 | - | - | 0 |
| 2026-12-21 08:15 | ep001 / ep002 / ep003 | | 1,217 / 49 / 1,100 | | | 0 |

Read 12-21 (diagnosis): ep001 and ep003 each got a ~1.1k test batch within hours. ep002 (23 s) got 49. ep004 and ep005 (57-61 s story chains) got almost nothing: never entered the Shorts feed test. File checks show no technical difference (all 720x1280 h264/aac, -16 LUFS, no notices, Public, not made for kids, same Buffer path). The only systematic difference is format: 2 of 2 long story reels = no reach; 2 of 3 short fact reels = ~1.1k reach. Small sample, so format is the best hypothesis, not proven. Corrective test: next reels are 30-40 s again.
| 2026-12-22 17:40 Dubai | ep006 Pillar (30 s short) | ~21 h | 647 | not read (Studio analytics pages return "Oops" in the pane) | - | 0 |
| 2026-12-22 17:40 Dubai | ep005 Slump (61 s) / ep004 Curing (58 s) | | 2 / 8 | | | 0 |
| 2026-12-22 17:40 Dubai | ep001 / ep002 / ep003 | | 1,217 / 49 / 1,132 | | | 0 |

Read 12-22: the diagnosis holds. The 30 s short (ep006) reached 647 views in ~21 h and is still growing; the two 58-61 s story reels got 2 and 8. Short format confirmed (3 of 4 short reels got reach, 0 of 2 long ones). Subscribers still 0 on all six: conversion is the next problem. ep007 (Slab casting, 28 s) keeps the format and CTA unchanged; the only change is the topic (a house-owner topic, Rahim's slab), so compare views and subs per 1k views against ep006.
| 2026-12-23 09:15 Dubai | ep007 Slab (29 s) | ~13 h | 591 | not read (Studio analytics pages still "Oops") | - | 0 |
| 2026-12-23 09:15 Dubai | ep006 Pillar (30 s) | ~1.7 d | 953 | | | 0 |
| 2026-12-23 09:15 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,217 | | | 0 |

Read 12-23: second 28-30 s short in a row got reach (ep007 591 in 13 h, ep006 953 in 1.7 d). Short format stays. Subs still 0 everywhere. Next change (one at a time): none to format; ep008 tests the topic only.
| 2026-12-24 08:55 Dubai | ep008 Retaining wall (30 s) | ~12 h | 254 | not read (retention pages not opened) | - | 0 (not read) |
| 2026-12-24 08:55 Dubai | ep007 Slab (29 s) / ep006 Pillar (30 s) | ~1.5 d / ~2.5 d | 991 / 960 | | | 0 |
| 2026-12-24 08:55 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,217 | | | 0 |

Read 12-24: 3 short reels in a row (ep006-008) are in the ~250-1000 range, so reach per short is stable at roughly 1k within 1-2 days. Channel comments still 0 on all videos; subs not confirmed above 0. Format unchanged; ep009 (Storm drain) tests the topic only.
| 2026-12-25 09:00 Dubai | ep009 Storm drain (30 s) | ~14 h | 393 | not read (analytics pages return "Oops") | - | 0 (not read) |
| 2026-12-25 09:00 Dubai | ep008 Retaining wall / ep007 Slab / ep006 Pillar | ~1.5 d / 2.5 d / 3.5 d | 437 / 1,003 / 973 | | | 0 |
| 2026-12-25 09:00 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-25: shorts (ep006-009) stay at roughly 400-1000 views each; no growth in reach per reel and Studio retention/subscriber pages still "Oops", so stayed-to-watch and subs are unread. Format unchanged (30 s short). ep010 (Kerb stone) changes the topic only.
| 2026-12-26 08:55 Dubai | ep010 Kerb stone (30 s) | ~15 h | 338 | not read (Studio analytics pages "Oops" again) | - | 0 (not read) |
| 2026-12-26 08:55 Dubai | ep009 Storm drain / ep008 Retaining wall / ep007 Slab / ep006 Pillar | ~2 d / 3 d / 4 d / 5 d | 1,171 / 534 / 1,008 / 978 | | | 0 |
| 2026-12-26 08:55 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-26: 30 s shorts stay at ~350-1,200 views in 1-2 days (ep009 best at 1,171); no format change needed. Retention and subscriber pages still "Oops", so stayed-to-watch and subs unread (0 comments on every video). ep011 (Road marking, 32 s) keeps format; changes only the topic (night/headlight visual with a car and glowing beads).
| 2026-12-28 09:00 Dubai | ep011 Road marking (33 s) | ~1 d (posted Sun 09:22) | 401 | not read (Studio analytics pages return "Oops" in the pane) | - | 0 (not read) |
| 2026-12-28 09:00 Dubai | ep010 Kerb stone / ep009 Storm drain / ep008 Retaining wall / ep007 Slab / ep006 Pillar | ~3 d / 4 d / 5 d / 6 d / 7 d | 614 / 1,176 / 534 / 1,010 / 987 | | | 0 |
| 2026-12-28 09:00 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-28: reach per 30 s short is stable at ~400-1,200 views, no growth, 0 comments on every video, so the follow/comment ask is not converting. Stayed-to-watch and subs still unread (Studio analytics pages not opened). Format unchanged; ep012 (Flyover girder) changes only the topic.
| 2026-12-29 08:55 Dubai | ep012 Flyover girder (31 s) | ~14 h | 196 | not read (list view only) | - | 0 (not read) |
| 2026-12-29 08:55 Dubai | ep011 Road marking / ep010 Kerb / ep009 Storm drain / ep008 Wall / ep007 Slab / ep006 Pillar | | 468 / 615 / 1,176 / 534 / 1,010 / 990 | | | 0 |
| 2026-12-29 08:55 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-29: ep012 at 196 in ~14 h is the slowest start so far (ep009 393, ep010 338 at the same age), still inside the ~200-1,200 band. 0 comments on all 12 videos. Stayed-to-watch and subs not read (list view only). Format unchanged; ep013 (Pile foundation) changes only the topic.
Note 12-29: Buffer createPost refused ep013 for both 12-29 and 12-30 with "maximum number of posts YouTube allows in a day (0)": quota shows 0, not a per-day clash. ep013 is ready (raw URL 200) but unscheduled.
| 2026-12-30 09:05 Dubai | ep013 Pile foundation (31 s) | ~13 h (Studio upload 12-29 19:30) | 83 | not read (list view only) | - | 0 (not read) |
| 2026-12-30 09:05 Dubai | ep012 Flyover / ep011 Road marking / ep010 Kerb / ep009 Storm drain / ep008 Wall / ep007 Slab / ep006 Pillar | | 232 / 469 / 615 / 1,176 / 534 / 1,010 / 993 | | | 0 |
| 2026-12-30 09:05 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-30: ep013 at 83 views in ~13 h is the weakest start of the short series (ep012 196 at 14 h); ep012 only 232 after 2 d. Reach per short is falling (last three: 469, 232, 83). 0 comments on all 13 videos. Hypothesis: topics are getting generic and the hook is weak; stayed-to-watch still unread. One change for ep014 (Waterproofing): hook in the first 2 s is a failure/result image (leaking ceiling) with a direct question. Format/length unchanged.
| 2026-12-31 08:55 Dubai | ep014 Waterproofing (27 s) | ~12 h | 69 | 14.1% / 85.9% | 0.1 h watch | 0 |
| 2026-12-31 08:55 Dubai | ep013 Pile foundation (31 s) | ~1.6 d | 84-85 | 18.2% / 81.8% | 0.1 h watch | 0 |
| 2026-12-31 08:55 Dubai | ep012 / ep011 / ep010 / ep009 / ep008 / ep007 / ep006 | | 240 / 469 / 619 / 1,176 / 534 / 1,010 / 995 | | | 0 |
| 2026-12-31 08:55 Dubai | ep005 / ep004 / ep003 / ep002 / ep001 | | 2 / 8 / 1,132 / 49 / 1,219 | | | 0 |

Read 12-31 (first retention read since 12-19): the last two shorts keep only 14-18% of viewers vs 66.6% for ep001 (44 s) and 50.1% for ep003, and reach is falling (240, 84, 69). Under the 55% rule the format must change. The 26-31 s fact reels are swiped away at the start, so the hook and shape are the problem, not the topic. ep015 (Brick bond) changes ONE thing: length back to ~38 s with a single wall built course by course (closest to ep001, the only reel that held viewers) and an open "what if" question as hook. CTA/captions/voice unchanged. Compare stayed % and avg view duration against ep013/ep014 tomorrow.
| 2027-01-02 08:58 Dubai | ep015 Brick bond (38 s) | ~1.5 d | 1,262 | 58.4% / 41.6% | 6.0 h watch | 0 |
| 2027-01-02 08:58 Dubai | ep014 / ep013 / ep012 / ep011 / ep010 | | 114 / 86 / 241 / 472 / 620 | | | 0 |
| 2027-01-02 08:58 Dubai | ep009 / ep008 / ep007 / ep006 / ep003 / ep001 | | 1,177 / 535 / 1,010 / ~995 / 1,132 / 1,219 | | | 0 |

Read 01-02: the length change worked. ep015 (38 s, one wall built course by course, question hook) got 1,262 views and 58.4% stayed (vs 14.1% and 18.2% for the two before it), 6.0 h watch, 98% Shorts feed, India 59%, Pakistan 18%, Nepal 8%. Above the 55% bar for the first time since ep001. Subscribers still 0 and 0 comments: conversion remains the open problem. No reel was made on Fri 01-01 (Blender session was not available); today's run was also late because Blender was not started at 08:40. ep016 (Plaster ke cracks, 34.7 s) keeps the format unchanged and changes only the topic.
