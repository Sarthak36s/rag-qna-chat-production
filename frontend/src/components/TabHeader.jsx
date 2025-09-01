// Tab Header Component
// Icons
const IndexIcon = () => (
  <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
  </svg>
);
const TabHeader = ({ tab, onIndexClick }) => (
  <div className="bg-gray-800 px-4 py-3 border-b border-gray-700 flex items-center justify-between">
    <div className="flex items-center">
      <span className="font-medium truncate max-w-xs">{tab.title}</span>
      <span className="ml-2 text-xs bg-blue-900 text-blue-200 px-2 py-1 rounded">
        {tab.indexedUrls?.length || 0} URLs indexed
      </span>
    </div>
    <button 
      onClick={onIndexClick}
      className="ml-2 p-1.5 text-sm bg-gray-700 rounded-md hover:bg-gray-600 transition-colors flex items-center gap-2"
      title="Index URL"
    >
      <span>Click icon to index url:</span>
      <IndexIcon />
    </button>
  </div>
);

export default TabHeader;
