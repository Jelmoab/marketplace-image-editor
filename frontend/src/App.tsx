import { useState } from 'react'
import './App.css'
import ProcessImagesView from './components/ProcessImagesView'
import ManageConfigsView from './components/ManageConfigsView'

type View = 'process' | 'configs'

function App() {
  const [currentView, setCurrentView] = useState<View>('process')

  return (
    <div className="min-h-screen bg-[#0f172a]">
      {/* Header with Navigation */}
      <header className="bg-[#1e293b] border-b border-[#334155]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <h1 className="text-3xl font-bold text-white">
              Marketplace Image Editor
            </h1>
          </div>

          {/* Navigation Tabs */}
          <nav className="flex space-x-8 pt-2 pb-2">
            <button
              onClick={() => setCurrentView('process')}
              className={`pb-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                currentView === 'process'
                  ? 'border-[#A8BDFE] text-[#A8BDFE]'
                  : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-gray-500'
              }`}
            >
              Process Images
            </button>
            <button
              onClick={() => setCurrentView('configs')}
              className={`pb-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                currentView === 'configs'
                  ? 'border-[#A8BDFE] text-[#A8BDFE]'
                  : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-gray-500'
              }`}
            >
              Manage Configs
            </button>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {currentView === 'process' ? (
          <ProcessImagesView />
        ) : (
          <ManageConfigsView />
        )}
      </main>
    </div>
  )
}

export default App
