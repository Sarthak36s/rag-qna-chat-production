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

