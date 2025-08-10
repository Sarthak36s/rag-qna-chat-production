
// Tab Header Component
const TabHeader = ({ tab, onIndexClick }) => (
  <div className="px-6 py-4 border-b border-gray-700 flex justify-between items-center">
    <div>
      <h1 className="text-lg font-medium">{tab.title}</h1>
      <p className="text-sm text-gray-400">
        {tab.indexedUrls?.length || 0} indexed sources
      </p>
    </div>
    <div>
      <button 
        onClick={onIndexClick}
        className="flex items-center px-3 py-1 bg-blue-600 rounded hover:bg-blue-700"
      >
        <Plus size={14} className="mr-1" />
        Index URL
      </button>
    </div>
  </div>
);

export default TabHeader;