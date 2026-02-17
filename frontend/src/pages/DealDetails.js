import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import axios from 'axios';
import { toast } from 'sonner';
import { ArrowLeft, Plus, Users, Trophy, Sparkles } from 'lucide-react';
import Confetti from 'react-confetti';
import { motion } from 'framer-motion';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function DealDetails() {
  const { dealId } = useParams();
  const navigate = useNavigate();
  const [deal, setDeal] = useState(null);
  const [entries, setEntries] = useState([]);
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [showConfetti, setShowConfetti] = useState(false);
  const [newEntry, setNewEntry] = useState({
    customer_name: '',
    customer_email: '',
    purchase_amount: ''
  });

  useEffect(() => {
    fetchDealDetails();
    fetchEntries();
  }, [dealId]);

  const fetchDealDetails = async () => {
    try {
      const response = await axios.get(`${API}/deals/${dealId}`);
      setDeal(response.data);
    } catch (error) {
      toast.error('Failed to load deal details');
      navigate('/business/dashboard');
    }
  };

  const fetchEntries = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/deals/${dealId}/entries`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setEntries(response.data);
    } catch (error) {
      console.error('Error fetching entries:', error);
    }
  };

  const handleAddEntry = async (e) => {
    e.preventDefault();
    
    // Validate purchase amount
    if (parseFloat(newEntry.purchase_amount) < deal.coupon_value) {
      toast.error(`Purchase amount must be at least $${deal.coupon_value}`);
      return;
    }
    
    try {
      const token = localStorage.getItem('token');
      await axios.post(`${API}/deals/${dealId}/entries`, newEntry, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      const calculatedCoupons = Math.floor(parseFloat(newEntry.purchase_amount) / deal.coupon_value);
      toast.success(`Entry added! ${calculatedCoupons} coupons assigned.`);
      
      setShowAddDialog(false);
      setNewEntry({
        customer_name: '',
        customer_email: '',
        purchase_amount: ''
      });
      fetchEntries();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add entry');
    }
  };

  const handleConductDraw = async () => {
    if (entries.length === 0) {
      toast.error('No entries available for draw');
      return;
    }

    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(`${API}/deals/${dealId}/draw`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success(`Winner: ${response.data.winner_entry.customer_name}! Draw #${response.data.winning_number}`);
      setShowConfetti(true);
      setTimeout(() => setShowConfetti(false), 8000);
      fetchDealDetails();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to conduct draw');
    }
  };

  if (!deal) {
    return (
      <div className="min-h-screen bg-cream pt-20 flex items-center justify-center">
        <p className="font-outfit text-gray-600">Loading...</p>
      </div>
    );
  }

  const totalTickets = entries.reduce((sum, entry) => sum + entry.tickets_count, 0);

  return (
    <div className="min-h-screen bg-cream pt-20 pb-12" data-testid="deal-details-page">
      {showConfetti && <Confetti recycle={false} numberOfPieces={800} />}
      
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <Button
          onClick={() => navigate('/business/dashboard')}
          variant="ghost"
          className="mb-6 text-maroon hover:bg-gold/10"
          data-testid="back-button"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Dashboard
        </Button>

        <div className="bg-white rounded-2xl p-8 border-2 border-gold/30 mb-8">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h1 className="font-playfair font-bold text-4xl text-primary mb-2 tracking-tight" data-testid="deal-title">
                {deal.festival_name}
              </h1>
              <p className="font-outfit text-gray-600" data-testid="deal-description">{deal.description}</p>
            </div>
            {deal.status === 'completed' && deal.winner_name && (
              <div className="bg-success text-white px-6 py-3 rounded-full" data-testid="winner-badge">
                <p className="font-vibes text-2xl">Winner</p>
                <p className="font-outfit font-semibold">{deal.winner_name}</p>
                {deal.winner_draw_number && (
                  <p className="font-outfit text-sm">Draw #{deal.winner_draw_number}</p>
                )}
              </div>
            )}
          </div>

          <div className="grid md:grid-cols-4 gap-4 mb-6">
            <div className="bg-gold/10 p-4 rounded-lg">
              <p className="text-sm font-outfit text-gray-600 mb-1">Coupon Value</p>
              <p className="font-playfair text-2xl font-bold text-primary" data-testid="coupon-value">${deal.coupon_value}</p>
            </div>
            <div className="bg-gold/10 p-4 rounded-lg">
              <p className="text-sm font-outfit text-gray-600 mb-1">Reward Type</p>
              <p className="font-playfair text-2xl font-bold text-primary capitalize" data-testid="reward">{deal.reward_type}</p>
            </div>
            <div className="bg-gold/10 p-4 rounded-lg">
              <p className="text-sm font-outfit text-gray-600 mb-1">End Date</p>
              <p className="font-playfair text-xl font-bold text-primary" data-testid="end-date">
                {new Date(deal.end_date).toLocaleDateString()}
              </p>
            </div>
            <div className="bg-gold/10 p-4 rounded-lg">
              <p className="text-sm font-outfit text-gray-600 mb-1">Status</p>
              <p className="font-playfair text-xl font-bold text-primary capitalize" data-testid="status">{deal.status}</p>
            </div>
          </div>

          {deal.status === 'active' && (
            <Button
              onClick={handleConductDraw}
              className="w-full bg-gradient-to-r from-gold via-[#FB8500] to-gold text-maroon hover:scale-105 transition-transform font-outfit font-semibold"
              disabled={entries.length === 0}
              data-testid="conduct-draw-button"
            >
              <Sparkles className="w-5 h-5 mr-2" />
              Conduct Lucky Draw
            </Button>
          )}
        </div>

        <div className="grid md:grid-cols-2 gap-6 mb-8">
          <Card className="p-6 border-t-4 border-gold bg-white" data-testid="participants-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-outfit text-sm text-gray-600 mb-1">Participants</p>
                <p className="font-playfair text-3xl font-bold text-primary" data-testid="participants-count">{entries.length}</p>
              </div>
              <div className="w-12 h-12 bg-gold/20 rounded-full flex items-center justify-center">
                <Users className="w-6 h-6 text-gold" />
              </div>
            </div>
          </Card>

          <Card className="p-6 border-t-4 border-primary bg-white" data-testid="tickets-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-outfit text-sm text-gray-600 mb-1">Total Tickets</p>
                <p className="font-playfair text-3xl font-bold text-primary" data-testid="total-tickets-count">{totalTickets}</p>
              </div>
              <div className="w-12 h-12 bg-primary/20 rounded-full flex items-center justify-center">
                <Trophy className="w-6 h-6 text-primary" />
              </div>
            </div>
          </Card>
        </div>

        <div className="flex justify-between items-center mb-6">
          <h2 className="font-playfair font-bold text-2xl text-primary">Entries</h2>
          {deal.status === 'active' && (
            <Dialog open={showAddDialog} onOpenChange={setShowAddDialog}>
              <DialogTrigger asChild>
                <Button
                  className="bg-gradient-to-r from-primary to-[#6A040F] text-white hover:scale-105 transition-transform"
                  data-testid="add-entry-button"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Add Entry
                </Button>
              </DialogTrigger>
              <DialogContent data-testid="add-entry-dialog">
                <DialogHeader>
                  <DialogTitle className="font-playfair text-2xl text-primary">Add Customer Entry</DialogTitle>
                </DialogHeader>
                <form onSubmit={handleAddEntry} className="space-y-4 mt-4">
                  <div>
                    <Label htmlFor="customer_name" className="font-outfit">Customer Name</Label>
                    <Input
                      id="customer_name"
                      value={newEntry.customer_name}
                      onChange={(e) => setNewEntry({ ...newEntry, customer_name: e.target.value })}
                      required
                      data-testid="customer-name-input"
                    />
                  </div>
                  <div>
                    <Label htmlFor="customer_email" className="font-outfit">Customer Email</Label>
                    <Input
                      id="customer_email"
                      type="email"
                      value={newEntry.customer_email}
                      onChange={(e) => setNewEntry({ ...newEntry, customer_email: e.target.value })}
                      required
                      data-testid="customer-email-input"
                    />
                  </div>
                  <div>
                    <Label htmlFor="purchase_amount" className="font-outfit">Purchase Amount ($)</Label>
                    <Input
                      id="purchase_amount"
                      type="number"
                      step="0.01"
                      value={newEntry.purchase_amount}
                      onChange={(e) => setNewEntry({ ...newEntry, purchase_amount: e.target.value })}
                      required
                      data-testid="purchase-amount-input"
                    />
                    {newEntry.purchase_amount && deal && (
                      <p className="text-sm text-gray-600 mt-2 font-outfit">
                        Will receive: <span className="font-semibold text-primary">
                          {Math.floor(parseFloat(newEntry.purchase_amount) / deal.coupon_value)} coupons
                        </span>
                      </p>
                    )}
                  </div>
                  <Button
                    type="submit"
                    className="w-full bg-gradient-to-r from-primary to-[#6A040F] text-white"
                    data-testid="submit-entry-button"
                  >
                    Add Entry
                  </Button>
                </form>
              </DialogContent>
            </Dialog>
          )}
        </div>

        {entries.length === 0 ? (
          <Card className="p-12 text-center bg-white" data-testid="no-entries-message">
            <Users className="w-16 h-16 mx-auto mb-4 text-gold" />
            <h3 className="font-playfair font-bold text-2xl text-primary mb-2">No entries yet</h3>
            <p className="font-outfit text-gray-600">Add customer entries to participate in the lucky draw</p>
          </Card>
        ) : (
          <div className="bg-white rounded-2xl overflow-hidden border-2 border-gold/30">
            <div className="overflow-x-auto">
              <table className="w-full" data-testid="entries-table">
                <thead className="bg-gold/10">
                  <tr>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Customer</th>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Email</th>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Purchase</th>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Coupons</th>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Draw Numbers</th>
                    <th className="px-6 py-4 text-left font-outfit font-semibold text-maroon">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {entries.map((entry, index) => (
                    <motion.tr
                      key={entry.id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.05 }}
                      className="border-t border-gold/20"
                      data-testid={`entry-row-${index}`}
                    >
                      <td className="px-6 py-4 font-outfit text-gray-800">{entry.customer_name}</td>
                      <td className="px-6 py-4 font-outfit text-gray-600">{entry.customer_email}</td>
                      <td className="px-6 py-4 font-playfair font-semibold text-primary">${entry.purchase_amount}</td>
                      <td className="px-6 py-4">
                        <span className="bg-gold/20 text-maroon px-3 py-1 rounded-full font-outfit font-semibold">
                          {entry.tickets_count}
                        </span>
                      </td>
                      <td className="px-6 py-4 font-outfit text-gray-600 text-sm">
                        {entry.draw_numbers && entry.draw_numbers.length > 0 ? (
                          <span>
                            #{entry.draw_numbers[0]}
                            {entry.draw_numbers.length > 1 && ` - #${entry.draw_numbers[entry.draw_numbers.length - 1]}`}
                          </span>
                        ) : (
                          <span className="text-gray-400">N/A</span>
                        )}
                      </td>
                      <td className="px-6 py-4 font-outfit text-gray-600">
                        {new Date(entry.created_at).toLocaleDateString()}
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}