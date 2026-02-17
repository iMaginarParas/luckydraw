import { useState, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { TicketCard } from '@/components/TicketCard';
import axios from 'axios';
import { toast } from 'sonner';
import { Search, Ticket, Trophy, RefreshCw } from 'lucide-react';
import { motion } from 'framer-motion';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function CustomerDashboard() {
  const [deals, setDeals] = useState([]);
  const [myEntries, setMyEntries] = useState([]);
  const [email, setEmail] = useState('');
  const [searchEmail, setSearchEmail] = useState('');
  const [activeTab, setActiveTab] = useState('deals');
  const [isRefreshing, setIsRefreshing] = useState(false);

  useEffect(() => {
    fetchActiveDeals();
    const user = JSON.parse(localStorage.getItem('user'));
    if (user && user.email) {
      setEmail(user.email);
      setSearchEmail(user.email);
    }
  }, []);

  useEffect(() => {
    if (searchEmail) {
      fetchMyEntries();
    }
  }, [searchEmail]);

  const fetchActiveDeals = async () => {
    try {
      const response = await axios.get(`${API}/deals/active`);
      setDeals(response.data);
    } catch (error) {
      console.error('Error fetching deals:', error);
    }
  };

  const fetchMyEntries = async () => {
    try {
      const response = await axios.get(`${API}/entries/my-entries?email=${searchEmail}`);
      setMyEntries(response.data);
    } catch (error) {
      console.error('Error fetching entries:', error);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!email) {
      toast.error('Please enter your email');
      return;
    }
    setSearchEmail(email);
  };

  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      await Promise.all([
        fetchActiveDeals(),
        searchEmail ? fetchMyEntries() : Promise.resolve()
      ]);
      toast.success('Dashboard refreshed successfully!');
    } catch (error) {
      toast.error('Failed to refresh dashboard');
    } finally {
      setIsRefreshing(false);
    }
  };

  return (
    <div className="min-h-screen bg-cream pt-20 pb-12" data-testid="customer-dashboard">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex justify-between items-start">
          <div>
            <h1 className="font-playfair font-bold text-4xl text-primary mb-2 tracking-tight" data-testid="dashboard-title">
              Festival Deals
            </h1>
            <p className="font-outfit text-gray-600">Browse active deals and check your tickets</p>
          </div>
          <Button
            onClick={handleRefresh}
            variant="outline"
            className="gap-2"
            disabled={isRefreshing}
          >
            <RefreshCw className={`w-4 h-4 ${isRefreshing ? 'animate-spin' : ''}`} />
            <span className="hidden sm:inline">{isRefreshing ? 'Refreshing...' : 'Refresh'}</span>
          </Button>
        </div>

        <div className="flex space-x-2 mb-8 border-b-2 border-gold/30">
          <button
            onClick={() => setActiveTab('deals')}
            className={`px-6 py-3 font-outfit font-semibold transition-colors ${
              activeTab === 'deals'
                ? 'text-primary border-b-4 border-primary'
                : 'text-gray-600 hover:text-primary'
            }`}
            data-testid="deals-tab"
          >
            Active Deals
          </button>
          <button
            onClick={() => setActiveTab('tickets')}
            className={`px-6 py-3 font-outfit font-semibold transition-colors ${
              activeTab === 'tickets'
                ? 'text-primary border-b-4 border-primary'
                : 'text-gray-600 hover:text-primary'
            }`}
            data-testid="tickets-tab"
          >
            My Tickets
          </button>
        </div>

        {activeTab === 'deals' && (
          <div>
            {deals.length === 0 ? (
              <Card className="p-12 text-center bg-white" data-testid="no-deals-message">
                <Ticket className="w-16 h-16 mx-auto mb-4 text-gold" />
                <h3 className="font-playfair font-bold text-2xl text-primary mb-2">No active deals</h3>
                <p className="font-outfit text-gray-600">Check back soon for exciting festival offers!</p>
              </Card>
            ) : (
              <div className="space-y-6">
                {deals.map((deal, index) => (
                  <motion.div
                    key={deal.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                  >
                    <TicketCard deal={deal} onClick={() => {}} />
                  </motion.div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'tickets' && (
          <div>
            <Card className="p-6 bg-white mb-8" data-testid="email-search-card">
              <form onSubmit={handleSearch} className="flex gap-4">
                <div className="flex-1">
                  <Label htmlFor="email" className="font-outfit mb-2 block">Enter your email to check tickets</Label>
                  <Input
                    id="email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="your@email.com"
                    data-testid="email-search-input"
                  />
                </div>
                <div className="flex items-end">
                  <Button
                    type="submit"
                    className="bg-gradient-to-r from-primary to-[#6A040F] text-white hover:scale-105 transition-transform"
                    data-testid="search-button"
                  >
                    <Search className="w-4 h-4 mr-2" />
                    Search
                  </Button>
                </div>
              </form>
            </Card>

            {searchEmail && (
              <div>
                {myEntries.length === 0 ? (
                  <Card className="p-12 text-center bg-white" data-testid="no-tickets-message">
                    <Trophy className="w-16 h-16 mx-auto mb-4 text-gold" />
                    <h3 className="font-playfair font-bold text-2xl text-primary mb-2">No tickets yet</h3>
                    <p className="font-outfit text-gray-600">Participate in festival deals to earn tickets!</p>
                  </Card>
                ) : (
                  <div className="space-y-6">
                    {myEntries.map((entry, index) => (
                      <motion.div
                        key={entry.deal.id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.1 }}
                      >
                        <TicketCard
                          deal={entry.deal}
                          onClick={() => {}}
                          showEntries={true}
                          totalTickets={entry.total_tickets}
                        />
                      </motion.div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}