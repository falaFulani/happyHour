# HappyHour Frontend

A simple HTML/CSS/JavaScript frontend for the HappyHour contribution management API.

## Setup

1. **Install Flask CORS** (if not already installed):
   ```bash
   pip install flask-cors
   ```

2. **Start the Flask backend**:
   ```bash
   cd ..
   flask run
   # or
   python app.py
   ```
   The API will run on `http://localhost:5000`

3. **Open the frontend**:
   - Simply open `index.html` in your web browser
   - Or use a local server:
     ```bash
     # Python 3
     python -m http.server 8000
     
     # Then open http://localhost:8000 in your browser
     ```

## Features

- **Members Management**: View, search, add, activate/deactivate members
- **Villages Management**: View, search, add villages
- **Contributions**: View contributions
- **Reports**: View reports and statistics

## API Configuration

The frontend is configured to connect to `http://localhost:5000/api` by default. To change this, edit the `API_BASE_URL` constant in `app.js`:

```javascript
const API_BASE_URL = 'http://your-api-url/api';
```

## Browser Compatibility

Works in all modern browsers that support:
- ES6 JavaScript (async/await, fetch API)
- CSS Grid and Flexbox

## Next Steps

For a more robust frontend, consider:

1. **React** - See `FRONTEND_OPTIONS.md` for React setup
2. **Vue.js** - See `FRONTEND_OPTIONS.md` for Vue setup
3. **TypeScript** - Add type safety
4. **Build Tools** - Use webpack/vite for bundling
5. **State Management** - Add Redux/Vuex for complex state

