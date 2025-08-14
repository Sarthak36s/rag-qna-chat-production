// Tab reducer for state management
const tabReducer = (state, action) => {
  let newState;
  
  switch (action.type) {
    case "INITIALIZE":
      return action.data;
      
    case "ADD_TAB":
      newState = {
        ...state,
        tabs: [...state.tabs, action.tab],
        activeTabId: action.tab.id
      };
      break;
      
    case "CLOSE_TAB": {
      const newTabs = state.tabs.filter(tab => tab.id !== action.tabId);
      const newActiveTabId = state.activeTabId === action.tabId 
        ? newTabs.length > 0 ? newTabs[newTabs.length - 1].id : null
        : state.activeTabId;
      newState = {
        ...state,
        tabs: newTabs,
        activeTabId: newActiveTabId
      };
      break;
    }
    
    case "SET_ACTIVE_TAB":
      newState = {
        ...state,
        activeTabId: action.tabId
      };
      break;
      

   case "UPDATE_TAB": {
        newState = {
            ...state,
            tabs: state.tabs.map(tab => 
            tab.id === action.tabId 
                ? { ...tab, ...action.updates }
                : tab
            )
        };
  break;
}
    case "SEND_MESSAGE": {
      newState = {
        ...state,
        tabs: state.tabs.map(tab => 
          tab.id === action.tabId 
            ? { 
                ...tab, 
                messages: [...tab.messages, action.message],
                inputValue: ""
              }
            : tab
        )
      };
      break;
    }
    // In your tabReducer
case "START_STREAMING": {
  newState = {
    ...state,
    tabs: state.tabs.map(tab => 
      tab.id === action.tabId 
        ? {
            ...tab,
            messages: tab.messages.map(msg => 
              msg.id === action.messageId
                ? { ...msg, isLoading: true }
                : msg
            )
          }
        : tab
    )
  };
  break;
}


    // New reducer case for streaming
case "UPDATE_MESSAGE": {
  return {
    ...state,
    tabs: state.tabs.map(tab => {
      if (tab.id === action.tabId) {
        return {
          ...tab,
          messages: tab.messages.map(msg => {
            if (msg.id === action.messageId) {
              return { 
                ...msg, 
                text: msg.text + action.chunk  // Append new chunk
              };
            }
            return msg;
          })
        };
      }
      return tab;
    })
  };
  break;
}

case "FINISH_STREAMING": {
  newState = {
    ...state,
    tabs: state.tabs.map(tab => 
      tab.id === action.tabId 
        ? {
            ...tab,
            messages: tab.messages.map(msg => 
              msg.id === action.messageId
                ? { ...msg, isLoading: false }
                : msg
            )
          }
        : tab
    )
  };
  break;
}
    
    case "RENAME_TAB": {
      newState = {
        ...state,
        tabs: state.tabs.map(tab =>
          tab.id === action.tabId
            ? { ...tab, title: action.title }
            : tab
        )
      };
      break;
    }

    
    
    default:
      return state;
  }
  
  return newState;
};
export default tabReducer;

