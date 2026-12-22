import { createApp } from 'vue'
import App from './App.vue'
import { makeRouter } from './router'
import { load } from './store'
import './style.css'

createApp(App).use(makeRouter()).mount('#app')
load()
