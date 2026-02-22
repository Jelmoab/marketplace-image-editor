import { useState } from 'react'
import './App.css'
import ProcessImagesView from './components/ProcessImagesView'
import ManageConfigsView from './components/ManageConfigsView'

type View = 'process' | 'configs'

function App() {
  const [currentView, setCurrentView] = useState<View>('process')

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header with Navigation */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <h1 className="text-3xl font-bold text-gray-900">
              Marketplace Image Editor
            </h1>
          </div>

          {/* Navigation Tabs */}
          <nav className="flex space-x-8 border-t border-gray-200 pt-4 pb-2">
            <button
              onClick={() => setCurrentView('process')}
              className={`pb-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                currentView === 'process'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              Process Images
            </button>
            <button
              onClick={() => setCurrentView('configs')}
              className={`pb-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                currentView === 'configs'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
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

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-center text-sm text-gray-500">
            Marketplace Image Editor v1.0.0
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
