# 📱 TELEGRAM GROUPS — WORKING EXPLAINED (Simple)

## Problem Kya Hai?
Telegram bot default mein **Privacy Mode ON** hota hai. Matlab:
- Group mein bot SIRF tab sunta hai jab usko `@botname` ya `/command` bola jaye
- Normal messages nahi sunta (privacy)

## Solution (2 Tareeke):
### Tareeka A: Privacy OFF (BotFather)
1. BotFather open karo (`@BotFather` search)
2. `/mybots` → apna bot select
3. `/setprivacy` → **Disable**
4. Bot ko group se nikal ke wapas add karo (cache clear)

### Tareeka B: Group Admin Banao (Easy)
- Bot ko group admin bana do
- Admin ko sab messages milte hain, privacy setting matter nahi karti

## Config (Hermes):
```yaml
telegram:
  group_allowed_chats:
    - "-1001234567890"  # group ID
  observe_unmentioned_group_messages: true
```

## Working Flow (Live Example):
```
[Team Group: "QuickKitAI Team"]
  ├─ User A: "Bot, aaj ke leads kya hain?" (@mention)
  ├─ User B: "Bot, CRM sync karo" (/command)
  └─ User C: "project status batao" (normal, no mention)
        ↓
  [Bot (Privacy OFF ya Admin)]
        ↓ sab messages sunta hai
  [Hermes Agent]
        ↓ context: kaunsa user, kaunsa group
  [Reply group mein]
```

## Real Scenario:
- Tumne "QuickKitAI Team" group banaya
- Bot add kiya + admin banaya
- User A bola: "Bot, client X ko follow-up bhejo"
- Bot ne CRM mein task banaya + group mein "Done ✅" bola
- Sab users ko dikh gaya

## Multi-User Isolation:
- Har user ka alag context (Hermes profiles)
- Ya ek shared bot sabke liye (team mode)

## Risk:
- LOW (Hermes native, free)
- Sirf group ID chahiye (get from @userinfobot ya group link)

## Tu Kya Karna Hai:
1. BotFather → privacy OFF (ya group admin)
2. Group ID de mujhe
3. Main config mein add kar dunga

**Baki 4 features bina confusion ke implement ho jayenge.**
