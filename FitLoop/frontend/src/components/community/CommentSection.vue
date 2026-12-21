<script setup>
import { onMounted, ref } from 'vue'

import {
  createComment,
  deleteComment,
  errorMessage,
  getComments,
  updateComment,
} from '@/api/community'

const props = defineProps({
  postId: { type: Number, required: true },
  currentUserId: { type: Number, default: null },
})
const emit = defineEmits(['count-change'])

const comments = ref([])
const newContent = ref('')
const editingId = ref(null)
const editingContent = ref('')
const savingEdit = ref(false)
const loading = ref(false)
const submitting = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  try {
    comments.value = (await getComments(props.postId)).data
  } catch (e) {
    error.value = errorMessage(e, '댓글을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!newContent.value.trim() || submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    const { data } = await createComment(props.postId, newContent.value)
    comments.value.push(data)
    newContent.value = ''
    emit('count-change', comments.value.length)
  } catch (e) {
    error.value = errorMessage(e, '댓글을 작성하지 못했습니다.')
  } finally {
    submitting.value = false
  }
}

// 저장할 때 created_at과 updated_at이 1초 넘게 다르면 수정한 댓글로 본다
const isEdited = (comment) => new Date(comment.updated_at) - new Date(comment.created_at) > 1000

function startEdit(comment) {
  editingId.value = comment.id
  editingContent.value = comment.content
  error.value = ''
}

function cancelEdit() {
  editingId.value = null
  error.value = ''
}

async function saveEdit(comment) {
  if (!editingContent.value.trim() || savingEdit.value) return
  // 바뀐 게 없으면 요청하지 않고 닫는다
  if (editingContent.value === comment.content) {
    cancelEdit()
    return
  }
  savingEdit.value = true
  error.value = ''
  try {
    const { data } = await updateComment(comment.id, editingContent.value)
    Object.assign(comment, data)
    editingId.value = null
  } catch (e) {
    error.value = errorMessage(e, '댓글을 수정하지 못했습니다.')
  } finally {
    savingEdit.value = false
  }
}

async function remove(comment) {
  if (!confirm('댓글을 삭제할까요?')) return
  try {
    await deleteComment(comment.id)
    comments.value = comments.value.filter((item) => item.id !== comment.id)
    emit('count-change', comments.value.length)
  } catch (e) {
    error.value = errorMessage(e, '댓글을 삭제하지 못했습니다.')
  }
}

onMounted(load)
</script>

<template>
  <section class="comments">
    <h3>댓글 {{ comments.length }}</h3>

    <form class="new" @submit.prevent="submit">
      <textarea v-model="newContent" maxlength="500" rows="2" placeholder="응원의 한마디를 남겨 보세요" />
      <button :disabled="submitting || !newContent.trim()">등록</button>
    </form>
    <p v-if="error" class="error">{{ error }}</p>
    <p v-if="loading" class="muted">불러오는 중...</p>
    <p v-else-if="!comments.length" class="muted">첫 댓글을 남겨 보세요.</p>

    <ul>
      <li v-for="comment in comments" :key="comment.id">
        <div class="meta">
          <strong>{{ comment.author.nickname }}</strong>
          <span class="muted">{{ new Date(comment.created_at).toLocaleString('ko-KR') }}<template v-if="isEdited(comment)"> · 수정됨</template></span>
          <span v-if="comment.author.id === props.currentUserId && editingId !== comment.id" class="tools">
            <button type="button" class="link" @click="startEdit(comment)">수정</button>
            <button type="button" class="link" @click="remove(comment)">삭제</button>
          </span>
        </div>
        <form v-if="editingId === comment.id" class="edit" @submit.prevent="saveEdit(comment)" @keydown.esc="cancelEdit">
          <textarea v-model="editingContent" maxlength="500" rows="2" aria-label="댓글 수정" />
          <button :disabled="!editingContent.trim() || savingEdit">{{ savingEdit ? '저장 중...' : '저장' }}</button>
          <button type="button" :disabled="savingEdit" @click="cancelEdit">취소</button>
        </form>
        <p v-else class="content">{{ comment.content }}</p>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.comments { display: grid; gap: 10px; }
h3 { margin: 0; }
.new, .edit { display: flex; gap: 8px; align-items: flex-start; }
textarea { flex: 1; padding: 8px; resize: vertical; font: inherit; }
ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 12px; }
.meta { display: flex; gap: 8px; align-items: baseline; }
.tools { margin-left: auto; display: flex; gap: 6px; }
.link { border: none; background: none; color: #475467; cursor: pointer; padding: 0; }
.content { margin: 4px 0 0; white-space: pre-line; }
.muted { color: #667085; font-size: 13px; }
.error { color: #d92d20; white-space: pre-line; }
</style>
