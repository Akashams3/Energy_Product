import { motion } from 'framer-motion';
import { Zap, Sun, Moon } from 'lucide-react';

export default function Header({ theme, toggleTheme }) {
  const isLight = theme === 'light';
  return (
    <header className="flex items-center justify-between py-5 px-8 border-b border-white/5 bg-black/30 backdrop-blur-md sticky top-0 z-50">
      <motion.div 
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        className="flex items-center gap-3"
      >
        <div className="relative flex items-center justify-center w-10 h-10 bg-neon/10 rounded-xl border border-neon/30">
          <Zap className="text-neon w-5 h-5 absolute" />
          <div className="absolute inset-0 bg-neon/20 blur-xl rounded-full" />
        </div>
        <div>
          <h1 className="font-syne font-bold text-xl tracking-tighter text-white leading-none">
            WATT<span className="text-neon">WISE</span> <span className="font-outfit font-light text-white/40 tracking-widest text-xs align-top ml-1">AI</span>
          </h1>
          <p className="text-[10px] font-mono text-white/30 tracking-wider">SMART ENERGY SCHEDULER</p>
        </div>
      </motion.div>

      <motion.div 
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        className="flex items-center gap-3"
      >
        <div className="flex items-center gap-2 px-3 py-1.5 bg-surface border border-white/10 rounded-full text-xs font-mono text-white/50">
          <span className="w-2 h-2 rounded-full bg-neon animate-pulse" />
          SYSTEM.ONLINE
        </div>

        {/* Theme toggle */}
        <button
          onClick={toggleTheme}
          className="flex items-center gap-2 px-3 py-1.5 rounded-full border transition-all duration-300 text-xs font-mono"
          style={isLight
            ? { background: '#111', borderColor: 'rgba(0,0,0,0.15)', color: '#f0f0f0' }
            : { background: 'rgba(255,255,255,0.07)', borderColor: 'rgba(255,255,255,0.1)', color: '#f0f0f0' }
          }
          title={isLight ? 'Switch to Dark' : 'Switch to Light'}
        >
          <motion.div
            key={theme}
            initial={{ rotate: -30, opacity: 0 }}
            animate={{ rotate: 0, opacity: 1 }}
            transition={{ duration: 0.25 }}
          >
            {isLight ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
          </motion.div>
          {isLight ? 'DARK' : 'LIGHT'}
        </button>
      </motion.div>
    </header>
  );
}
