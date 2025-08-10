// Indexing Modal Component
const IndexingModal = ({ onClose, onSubmit }) => {
  const [url, setUrl] = useState("");
  
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center">
      <div className="bg-gray-800 rounded-lg p-6 w-96">
        <h3 className="text-lg mb-4">Index URL</h3>
        <input
          type="text"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com"
          className="w-full px-3 py-2 bg-gray-700 rounded mb-4"
        />
        <div className="flex justify-end space-x-2">
          <button onClick={onClose} className="px-4 py-2 border border-gray-600 rounded">
            Cancel
          </button>
          <button 
            onClick={() => onSubmit(url)} 
            className="px-4 py-2 bg-blue-600 rounded"
          >
            Index
          </button>
        </div>
      </div>
    </div>
  );
};

export default IndexingModal;