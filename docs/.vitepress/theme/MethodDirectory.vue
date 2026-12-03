<script setup>
import { computed, nextTick, ref } from 'vue'
import { withBase } from 'vitepress'
import edition from './cards.generated.json'

const query = ref('')
const selected = ref('')
const normal = value => value.normalize('NFKC').toLowerCase()
const terms = computed(() => normal(query.value).trim().split(/\s+/).filter(Boolean))
const sections = computed(() => edition.groups
  .filter(group => !selected.value || group.id === selected.value)
  .map(group => ({ ...group, cards: edition.cards.filter(card =>
    card.group === group.id && terms.value.every(term =>
      normal([card.title, card.task, card.outcome, card.category].join(' ')).includes(term)
    )
  ) }))
  .filter(group => group.cards.length))
const count = computed(() => sections.value.reduce((sum, group) => sum + group.cards.length, 0))

function clearFilters() {
  query.value = ''
  selected.value = ''
}

async function jumpToGroup(event, id) {
  if ((!query.value && !selected.value) || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return
  event.preventDefault()
  clearFilters()
  await nextTick()
  history.pushState(history.state, '', '#' + id)
  document.getElementById(id)?.scrollIntoView()
}
</script>

<template>
  <section class="method-directory" aria-labelledby="method-directory-title">
    <h1 id="method-directory-title">方法卡目录</h1>
    <p class="directory-intro">按研究任务找方法。先看适用任务、输入与产出，再打开正文查看实现和验证细节。</p>
    <nav class="index-links" aria-label="跳到方法分类">
      <button type="button" v-if="selected || query" @click="clearFilters">查看全部分类</button>
      <a v-for="group in edition.groups" :key="group.id" :href="'#' + group.id"
        @click="jumpToGroup($event, group.id)">{{ group.label }}</a>
    </nav>
    <div class="directory-tools">
      <label>搜索方法<input v-model="query" type="search" placeholder="如回归、PCA、时间序列" autocomplete="off"></label>
      <label>研究任务<select v-model="selected">
        <option value="">全部分类</option>
        <option v-for="group in edition.groups" :key="group.id" :value="group.id">{{ group.label }}</option>
      </select></label>
      <span aria-live="polite" role="status">{{ count }} 张</span>
    </div>
    <p v-if="!count" class="empty-state">没有匹配的方法卡。<button type="button" @click="clearFilters">重置筛选</button></p>
    <section v-for="group in sections" :id="group.id" :key="group.id" class="directory-section">
      <h2>{{ group.label }} <small>{{ group.cards.length }} 张</small></h2>
      <div class="method-grid">
        <article v-for="card in group.cards" :key="card.link" class="method-card">
          <h3><a :href="withBase(card.link)">{{ card.title }}</a></h3>
          <p>{{ card.task }}</p>
          <p class="card-output">{{ card.outcome }}</p>
        </article>
      </div>
    </section>
  </section>
</template>
