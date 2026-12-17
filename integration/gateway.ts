// Run from a verified FreeLLMAPI 08514c9 checkout. Only temporary local data.
import {nodeSqliteFactory} from './server/src/db/node-sqlite.js'
import {createApp} from './server/src/app.js'
import {initDb,getUnifiedApiKey} from './server/src/db/index.js'
import {applyDeclarativeConfigFromEnv} from './server/src/services/declarative-config.js'
import {writeFileSync} from 'node:fs'
import {randomBytes} from 'node:crypto'
process.env.ENCRYPTION_KEY=randomBytes(32).toString('hex')
process.env.FREEAPI_CONFIG_JSON=JSON.stringify({customProviders:[{baseUrl:"http://127.0.0.1:3312/v1",apiKey:process.env.LOCAL_PROVIDER,label:"Local CPU",models:["err-qwen"]}]})
const db=initDb(':memory:', {factory:nodeSqliteFactory})
applyDeclarativeConfigFromEnv()
db.prepare("insert into media_models(platform,model_id,display_name,modality,key_id) select 'custom','err-piper','Piper','audio',id from api_keys where platform='custom' limit 1").run()
createApp().listen(3311,'127.0.0.1',()=>writeFileSync(process.env.LOCAL_FILE!,getUnifiedApiKey(),{mode:0o600}))
