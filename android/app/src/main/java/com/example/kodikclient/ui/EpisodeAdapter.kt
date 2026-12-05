package com.example.kodikclient.ui

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.ListAdapter
import androidx.recyclerview.widget.RecyclerView
import com.example.kodikclient.R
import com.example.kodikclient.data.Episode
import com.example.kodikclient.databinding.ItemEpisodeBinding

class EpisodeAdapter(
    private val onClick: (Episode) -> Unit
) : ListAdapter<Episode, EpisodeAdapter.Holder>(Diff) {

    var playingUrl: String? = null
        set(value) {
            if (field == value) return
            val old = field
            field = value
            currentList.forEachIndexed { i, ep -> if (ep.url == old || ep.url == value) notifyItemChanged(i) }
        }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): Holder =
        Holder(ItemEpisodeBinding.inflate(LayoutInflater.from(parent.context), parent, false))

    override fun onBindViewHolder(holder: Holder, position: Int) = holder.bind(getItem(position))

    inner class Holder(private val binding: ItemEpisodeBinding) : RecyclerView.ViewHolder(binding.root) {
        fun bind(episode: Episode) {
            val ctx = binding.root.context
            binding.episodeTitle.text =
                if (episode.isMovie) ctx.getString(R.string.movie)
                else ctx.getString(R.string.season_episode, episode.season, episode.number)
            binding.episodeSubtitle.text = episode.title
            binding.root.isActivated = episode.url == playingUrl
            binding.root.setOnClickListener { onClick(episode) }
        }
    }

    private object Diff : DiffUtil.ItemCallback<Episode>() {
        override fun areItemsTheSame(a: Episode, b: Episode) = a.url == b.url
        override fun areContentsTheSame(a: Episode, b: Episode) = a == b
    }
}
