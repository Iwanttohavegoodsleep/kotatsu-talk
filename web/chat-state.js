// Pure conversation state: a counter that changes on every Start/End (so a
// reply from an old conversation can be dropped) and the message history.
// No DOM here, so node --test can cover it.

export function createChatState() {
  return { conversationId: 0, history: [] };
}

export function startConversation(state) {
  state.conversationId += 1;
  state.history.length = 0;
  return state.conversationId;
}

export function endConversation(state) {
  state.conversationId += 1;
  state.history.length = 0;
  return state.conversationId;
}

export function currentConversation(state) {
  return state.conversationId;
}

export function isStale(state, conversationId) {
  return conversationId !== state.conversationId;
}

// Record a finished turn. userText is null for the tutor's opening line.
// spoken marks a turn that came through speech-to-text (the review needs it).
// Called only after the reply arrived, so a failed send never touches history.
export function commitTurn(state, userText, replyText, spoken = false) {
  if (userText !== null) {
    state.history.push({ role: "user", content: userText, spoken });
  }
  state.history.push({ role: "assistant", content: replyText });
}
