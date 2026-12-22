import { createRouter, createWebHashHistory } from 'vue-router'
import ListView from './views/ListView.vue'
import DetailView from './views/DetailView.vue'
import ContributeView from './views/ContributeView.vue'

export const routes = [
  { path: '/', name: 'list', component: ListView },
  { path: '/mod/:id', name: 'mod', component: DetailView, props: true },
  { path: '/contribute', name: 'contribute', component: ContributeView },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]
export const makeRouter = (history = createWebHashHistory()) => createRouter({ history, routes })
