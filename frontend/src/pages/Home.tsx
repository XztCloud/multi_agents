import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';

// Image animation component for smooth transitions between images
const AnimatePresenceImage: React.FC<{
  images: string[];
  currentIndex: number;
  className?: string;
}> = ({ images, currentIndex, className }) => {
  return (
    <motion.img
      key={currentIndex}
      src={images[currentIndex]}
      alt={`AI Assistant Feature ${currentIndex + 1}`}
      className={className}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 1 }}
    />
  );
};

// Generated images for the hero section
const heroImages = [
  "https://space.coze.cn/api/coze_space/gen_image?image_size=landscape_16_9&prompt=Modern%20AI%20assistant%20interface%20with%20futuristic%20design%20elements%20and%20glowing%20blue%20accent%20colors&sign=64b74e06524c62ea054f52a7559c3193",
  "https://space.coze.cn/api/coze_space/gen_image?image_size=landscape_16_9&prompt=Creative%20text%20transformation%20concept%20with%20various%20style%20options%20floating%20around&sign=7edd51451d54320cd27e2609eda64704",
  "https://space.coze.cn/api/coze_space/gen_image?image_size=landscape_16_9&prompt=Futuristic%20chat%20interface%20with%20AI%20assistant%20responding%20in%20different%20creative%20styles&sign=17d113e62ca52c8494bfb7bb5e098e31"
];

// Features data
const features = [
  {
    title: "Style Transformation",
    description: "Convert your text into various artistic and professional styles with our advanced AI.",
    icon: "🎨"
  },
  {
    title: "Creative Writing",
    description: "Get assistance with creative writing projects, from poetry to storytelling.",
    icon: "✍️"
  },
  {
    title: "Language Translation",
    description: "Translate text between different languages while preserving style and tone.",
    icon: "🌐"
  }
];

const Home: React.FC = () => {
  const [currentImageIndex, setCurrentImageIndex] = useState(0);
  
  // Rotate hero images every 5 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentImageIndex((prevIndex) => (prevIndex + 1) % heroImages.length);
    }, 5000);
    
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f0f0f] to-[#1a1a2e] text-gray-100 font-sans overflow-hidden">
      {/* Animated background elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-blue-500/10 rounded-full filter blur-[100px] animate-blob"></div>
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-purple-500/10 rounded-full filter blur-[100px] animate-blob animation-delay-2000"></div>
        <div className="absolute top-1/2 right-1/3 w-96 h-96 bg-teal-500/10 rounded-full filter blur-[100px] animate-blob animation-delay-4000"></div>
      </div>
      
      {/* Hero Section */}
      <section className="relative min-h-screen flex flex-col items-center justify-center px-4 py-20 overflow-hidden">
        {/* Hero Image Carousel */}
        <motion.div 
          className="absolute inset-0 flex items-center justify-center z-0 opacity-20 pointer-events-none"
          animate={{ scale: [1, 1.05, 1] }}
          transition={{ duration: 20, repeat: Infinity, repeatType: "reverse" }}
        >
          <AnimatePresenceImage 
            images={heroImages} 
            currentIndex={currentImageIndex} 
            className="w-full max-w-4xl h-auto object-cover rounded-2xl shadow-2xl" 
          />
        </motion.div>
        
        {/* Hero Content */}
        <div className="relative z-10 text-center max-w-4xl mx-auto space-y-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
          >
            <h1 className="text-5xl md:text-7xl font-extrabold mb-6 leading-tight">
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-purple-500 to-teal-400">
                AI Style Assistant
              </span>
            </h1>
            <p className="text-xl md:text-2xl text-gray-300 max-w-3xl mx-auto">
              Transform your words into art. Experience the power of AI-driven text styling and creative assistance.
            </p>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="flex flex-col sm:flex-row items-center justify-center gap-4"
          >
            <Link 
              to="/login" 
              className="inline-flex items-center justify-center px-8 py-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-full shadow-lg hover:shadow-blue-500/20 transition-all duration-300 transform hover:-translate-y-1 text-lg w-full sm:w-auto"
            >
              Get Started
              <svg className="ml-2 w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
              </svg>
            </Link>
            
            <button 
              onClick={() => {
                document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' });
              }}
              className="inline-flex items-center justify-center px-8 py-4 border border-gray-700 hover:border-gray-500 bg-transparent text-gray-300 hover:text-white font-semibold rounded-full transition-all duration-300 text-lg w-full sm:w-auto"
            >
              Learn More
              <svg className="ml-2 w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.6 }}
            className="flex items-center justify-center space-x-8 mt-12"
          >
            <div className="flex flex-col items-center">
              <span className="text-3xl font-bold text-blue-400">500K+</span>
              <span className="text-gray-400 mt-1">Users</span>
            </div>
            <div className="h-12 w-px bg-gray-700"></div>
            <div className="flex flex-col items-center">
              <span className="text-3xl font-bold text-purple-400">10M+</span>
              <span className="text-gray-400 mt-1">Messages</span>
            </div>
            <div className="h-12 w-px bg-gray-700"></div>
            <div className="flex flex-col items-center">
              <span className="text-3xl font-bold text-teal-400">20+</span>
              <span className="text-gray-400 mt-1">Styles</span>
            </div>
          </motion.div>
        </div>
        
        {/* Scroll indicator */}
        <motion.div 
          className="absolute bottom-10 left-1/2 transform -translate-x-1/2 animate-bounce"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1, duration: 1 }}
        >
          <svg className="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
          </svg>
        </motion.div>
      </section>
      
      {/* Features Section */}
      <section id="features" className="relative py-20 px-4">
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold mb-4 text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-teal-400">
              Powerful Features
            </h2>
            <p className="text-xl text-gray-400 max-w-3xl mx-auto">
              Unlock your creativity with our advanced AI text styling capabilities
            </p>
          </motion.div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: index * 0.2 }}
                viewport={{ once: true }}
                whileHover={{ y: -5, transition: { duration: 0.2 } }}
                className="bg-[#1a1a1a]/60 backdrop-blur-sm p-8 rounded-xl border border-gray-800 shadow-lg hover:shadow-blue-500/5 transition-all duration-300"
              >
                <div className="text-4xl mb-6">{feature.icon}</div>
                <h3 className="text-xl font-semibold mb-3 text-white">{feature.title}</h3>
                <p className="text-gray-400">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>
      
      {/* CTA Section */}
      <section className="relative py-20 px-4">
        <div className="max-w-4xl mx-auto relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className="bg-gradient-to-r from-blue-900/40 to-purple-900/40 backdrop-blur-md p-12 rounded-2xl border border-blue-800/30 shadow-2xl text-center"
          >
            <h2 className="text-3xl md:text-4xl font-bold mb-6 text-white">Ready to Transform Your Text?</h2>
            <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
              Join thousands of users who are already using our AI assistant to enhance their communication.
            </p>
            <Link 
              to="/login" 
              className="inline-flex items-center justify-center px-8 py-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-full shadow-lg hover:shadow-blue-500/20 transition-all duration-300 transform hover:-translate-y-1 text-lg"
            >
              Sign Up Now
              <svg className="ml-2 w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
              </svg>
            </Link>
          </motion.div>
        </div>
      </section>
      
      {/* Footer */}
      <footer className="relative py-10 px-4 border-t border-gray-800">
        <div className="max-w-6xl mx-auto text-center">
          <div className="text-xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-500 mb-6">
            AI Style Assistant
          </div>
          <div className="flex justify-center space-x-6 mb-6">
            <a href="#" className="text-gray-400 hover:text-white transition-colors">
              <i className="fab fa-twitter text-xl"></i>
            </a>
            <a href="#" className="text-gray-400 hover:text-white transition-colors">
              <i className="fab fa-facebook-f text-xl"></i>
            </a>
            <a href="#" className="text-gray-400 hover:text-white transition-colors">
              <i className="fab fa-instagram text-xl"></i>
            </a>
            <a href="#" className="text-gray-400 hover:text-white transition-colors">
              <i className="fab fa-github text-xl"></i>
            </a>
          </div>
          <div className="text-gray-500 text-sm">
            © 2026 AI Style Assistant. All rights reserved.
          </div>
        </div>
      </footer>
      
      {/* Add some global styles for animations */}
      <style jsx global>{`
        @keyframes blob {
          0% { transform: translate(0px, 0px) scale(1); }
          33% { transform: translate(30px, -50px) scale(1.1); }
          66% { transform: translate(-20px, 20px) scale(0.9); }
          100% { transform: translate(0px, 0px) scale(1); }
        }
        .animate-blob {
          animation: blob 20s infinite alternate;
        }
        .animation-delay-2000 {
          animation-delay: 2s;
        }
        .animation-delay-4000 {
          animation-delay: 4s;
        }
      `}</style>
    </div>
  );
};



export default Home;