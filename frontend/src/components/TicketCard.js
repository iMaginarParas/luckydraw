import { motion } from 'framer-motion';
import { Calendar, DollarSign, Ticket } from 'lucide-react';
import { Button } from '@/components/ui/button';

export const TicketCard = ({ deal, onClick, showEntries = false, totalTickets = 0 }) => {
  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };

  return (
    <motion.div
      whileHover={{ y: -4, boxShadow: '0 20px 40px rgba(157, 2, 8, 0.15)' }}
      className="bg-white rounded-2xl overflow-hidden border-2 border-gold/30 cursor-pointer relative"
      onClick={onClick}
      data-testid={`deal-card-${deal.id}`}
    >
      <div className="absolute top-4 right-4 z-10">
        {deal.status === 'completed' && deal.winner_name && (
          <span className="bg-success text-white px-4 py-1 rounded-full text-sm font-outfit font-medium" data-testid="winner-badge">
            Winner: {deal.winner_name}
          </span>
        )}
        {deal.status === 'active' && (
          <span className="bg-gold text-maroon px-4 py-1 rounded-full text-sm font-outfit font-medium" data-testid="active-badge">
            Active
          </span>
        )}
      </div>

      <div className="flex flex-col md:flex-row">
        <div className="md:w-1/3 h-48 md:h-auto overflow-hidden bg-gradient-to-br from-gold/20 to-primary/10">
          {deal.image_url ? (
            <img
              src={deal.image_url}
              alt={deal.festival_name}
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center">
              <Ticket className="w-16 h-16 text-gold" />
            </div>
          )}
        </div>

        <div className="flex-1 p-6 border-l-4 border-dashed border-gold/40">
          <h3 className="font-playfair font-bold text-2xl text-primary mb-2 tracking-tight" data-testid="deal-title">
            {deal.festival_name}
          </h3>
          <p className="font-outfit text-gray-600 mb-4 line-clamp-2" data-testid="deal-description">
            {deal.description}
          </p>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="flex items-center space-x-2">
              <DollarSign className="w-5 h-5 text-gold" />
              <div>
                <p className="text-xs text-gray-500 font-outfit">Coupon Value</p>
                <p className="font-playfair font-semibold text-maroon" data-testid="coupon-value">${deal.coupon_value}</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Ticket className="w-5 h-5 text-gold" />
              <div>
                <p className="text-xs text-gray-500 font-outfit">Reward Type</p>
                <p className="font-playfair font-semibold text-maroon capitalize" data-testid="reward-type">
                  {deal.reward_type}
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center space-x-2 mb-4">
            <Calendar className="w-4 h-4 text-gold" />
            <p className="text-sm font-outfit text-gray-600">
              Ends: <span className="font-semibold text-maroon" data-testid="end-date">{formatDate(deal.end_date)}</span>
            </p>
          </div>

          {showEntries && totalTickets > 0 && (
            <div className="bg-gold/10 rounded-lg p-3 border border-gold/30">
              <p className="text-sm font-outfit">
                <span className="font-vibes text-xl text-primary" data-testid="my-tickets">{totalTickets}</span>
                <span className="text-gray-600 ml-2">tickets earned</span>
              </p>
            </div>
          )}

          {!showEntries && (
            <Button
              className="w-full bg-gradient-to-r from-primary to-[#6A040F] text-white hover:scale-105 transition-transform"
              data-testid="view-deal-button"
            >
              View Details
            </Button>
          )}
        </div>
      </div>

      <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-gold via-primary to-gold"></div>
    </motion.div>
  );
};