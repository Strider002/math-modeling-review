<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import figures from './figures.json'

const query = ref('')
const selected = ref('全部')
const groups = ['全部', ...new Set(figures.map(row => row.group))]
const terms = computed(() => query.value.normalize('NFKC').trim().toLowerCase().split(/\s+/).filter(Boolean))
const filtered = computed(() => figures.filter(row =>
  (selected.value === '全部' || row.group === selected.value) &&
  terms.value.every(term => [row.model, row.figure, row.table, row.condition].join(' ').normalize('NFKC').toLowerCase().includes(term))
))
</script>

<template>
  <section class="figure-finder" aria-label="模型与论文图表筛选">
    <h1>模型与论文图表速查</h1>
    <p class="directory-intro">按模型查候选图表。根据论文主张，核对现有结果、所需字段和图表适用条件。</p>
    <div class="directory-tools">
      <label>搜索模型、图形或指标<input id="figure-query" v-model="query" type="search" placeholder="如回归、PCA、混淆矩阵" autocomplete="off"></label>
      <span aria-live="polite" role="status">{{ filtered.length }} 项</span>
    </div>
    <div class="filter-tabs" role="group" aria-label="按任务筛选">
      <button v-for="group in groups" :key="group" :aria-pressed="selected === group" @click="selected = group">{{ group }}</button>
    </div>
    <div class="figure-results">
      <article v-for="row in filtered" :key="row.model" class="figure-card">
        <span class="group-tag">{{ row.group }}</span><h2>{{ row.model }}</h2>
        <dl><dt>候选图</dt><dd>{{ row.figure }}</dd><dt>配套表</dt><dd>{{ row.table }}</dd><dt>适用条件</dt><dd>{{ row.condition }}</dd></dl>
        <a :href="withBase(row.link)">查看坐标、字段与审查点</a>
      </article>
    </div>
    <p v-if="filtered.length === 0" class="empty-state">没有匹配项。<button type="button" @click="query=''; selected='全部'">重置筛选</button></p>
  </section>
</template>
